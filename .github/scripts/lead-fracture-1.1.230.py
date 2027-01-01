from pathlib import Path

ROOT = Path("source-project")

def edit(rel, old, new, count=1):
    p = ROOT / rel
    s = p.read_text()
    n = s.count(old)
    if n != count:
        raise SystemExit(f"{rel}: expected {count} matches, found {n}: {old[:100]!r}")
    p.write_text(s.replace(old, new))

models = "app/src/main/java/com/example/ecgsimulator/EcgModels.kt"
edit(models,
'''settings.scenarioPacing !in setOf("Стимуляция с захватом (capture)", "Стимуляция с псевдофузией", "Стимуляция с pacemaker-mediated tachycardia (PMT)", "Стимуляция с pacemaker syndrome")''',
'''settings.scenarioPacing !in setOf("Стимуляция с захватом (capture)", "Стимуляция с псевдофузией", "Стимуляция с pacemaker-mediated tachycardia (PMT)", "Стимуляция с pacemaker syndrome", "Повреждение электрода (lead fracture)")''')
edit(models,
'''    settings.isPacemakerSyndromeScenario() -> "VVI"
    else -> canonicalPacingMode(settings.scenarioPacing) ?: settings.pacingMode''',
'''    settings.isPacemakerSyndromeScenario() || settings.isLeadFractureScenario() -> "VVI"
    else -> canonicalPacingMode(settings.scenarioPacing) ?: settings.pacingMode''')

timing = "app/src/main/java/com/example/ecgsimulator/EcgRhythmTiming.kt"
edit(timing,
'''internal fun EcgSettings.isPacemakerSyndromeScenario(): Boolean =
    hasIndependentPacingSelection(this) && scenarioPacing == "Стимуляция с pacemaker syndrome"

internal fun EcgSettings.isPmtScenario():''',
'''internal fun EcgSettings.isPacemakerSyndromeScenario(): Boolean =
    hasIndependentPacingSelection(this) && scenarioPacing == "Стимуляция с pacemaker syndrome"

internal fun EcgSettings.isLeadFractureScenario(): Boolean =
    hasIndependentPacingSelection(this) && scenarioPacing == "Повреждение электрода (lead fracture)"

internal fun EcgSettings.isPmtScenario():''')

adapters = "app/src/main/java/com/example/ecgsimulator/EcgScenarioEngineAdapters.kt"
edit(adapters,
'''            "Стимуляция с pacemaker syndrome"
        )''',
'''            "Стимуляция с pacemaker syndrome", "Повреждение электрода (lead fracture)"
        )''')
edit(adapters,
'''    settings.isPmtScenario() || settings.isPacemakerSyndromeScenario() -> settings.pacingRate''',
'''    settings.isPmtScenario() || settings.isPacemakerSyndromeScenario() || settings.isLeadFractureScenario() -> settings.pacingRate''', 2)

wave = "app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt"
edit(wave,
'''    val pacingPmt = independentPacing && s.scenarioPacing == "Стимуляция с pacemaker-mediated tachycardia (PMT)"
    val independentPacingFault''',
'''    val pacingPmt = independentPacing && s.scenarioPacing == "Стимуляция с pacemaker-mediated tachycardia (PMT)"
    // A ventricular lead fracture is represented as intermittent loss of capture:
    // the generator still emits a spike, but every second paced beat fails to depolarize.
    val pacingLeadFracture = independentPacing && s.isLeadFractureScenario()
    val independentPacingFault''')
edit(wave,
'''    val pacingNonCapture = pacingFaultMode == "Потеря захвата стимулятора"''',
'''    val pacingNonCapture = pacingFaultMode == "Потеря захвата стимулятора" ||
        (pacingLeadFracture && Math.floorMod(beatNo, 2) == 0)''')
edit(wave,
'''    val pacingFault = pacingNonCapture || pacingOutputFailure || pacingUndersensing || pacingOversensing''',
'''    val pacingFault = pacingNonCapture || pacingOutputFailure || pacingUndersensing || pacingOversensing || pacingLeadFracture''')
edit(wave,
'''    val nonCaptureSuppressesIntrinsic = pacingNonCapture && !independentPacing''',
'''    val nonCaptureSuppressesIntrinsic = pacingNonCapture && (!independentPacing || pacingLeadFracture)''')

test = "app/src/test/java/com/example/ecgsimulator/PacingModesWaveformTest.kt"
edit(test,
'''    @Test
    fun exactPacingFaultSynonymsResolveToImplementedWaveformModes() {''',
'''    @Test
    fun leadFractureProducesIntermittentVentricularLossOfCapture() {
        val fracture = EcgSettings(
            rhythm = EcgRhythmKeys.SINUS,
            pacingMode = "DDD",
            pacingRate = 70f,
            heartRate = 70f,
            scenarioPacing = "Повреждение электрода (lead fracture)"
        ).normalized()
        assertTrue(scenarioOptionHasWaveformSupport(5, "Повреждение электрода (lead fracture)"))
        assertTrue(fracture.isLeadFractureScenario())
        assertTrue(hasIndependentPacingSelection(fracture))
        assertEquals("VVI", activePacingMode(fracture))
        assertEquals(70f, waveformCycleRate(fracture), 0.001f)
        assertEquals(70f, displayedHeartRate(fracture), 0.001f)

        val qrsPhase = 0.53f
        val spikePhase = qrsPhase - 0.018f
        for (lead in allLeads) {
            for (beatNo in 0..5) {
                for (phase in samplePhases) {
                    val signal = ecgWave(phase, fracture, lead, false, false, beatNo)
                    assertTrue("Non-finite lead-fracture signal: lead=$lead beat=$beatNo phase=$phase", signal.isFinite())
                }
                // Verify a pacing artifact is emitted on every cycle, including failed capture.
                val lowOutput = fracture.copy(ventricularOutputAmplitude = 1f)
                val highOutput = fracture.copy(ventricularOutputAmplitude = 5f)
                val spikeDelta = ecgWave(spikePhase, highOutput, lead, false, false, beatNo) -
                    ecgWave(spikePhase, lowOutput, lead, false, false, beatNo)
                assertEquals(
                    "Lead fracture must retain a pacing artifact on every cycle in $lead",
                    (5f - 1f) / AMPLITUDE_REFERENCE * VENTRICULAR_SPIKE_BASE,
                    spikeDelta,
                    0.0002f
                )
            }
        }
        val qrsWindow = (0..20).map { 0.48f + it * 0.006f }
        val failedCapture = qrsWindow.map { ecgWave(it, fracture, "II", false, false, 0) }
        val capturedBeat = qrsWindow.map { ecgWave(it, fracture, "II", false, false, 1) }
        val failedPeakToPeak = (failedCapture.maxOrNull() ?: 0f) - (failedCapture.minOrNull() ?: 0f)
        val capturedPeakToPeak = (capturedBeat.maxOrNull() ?: 0f) - (capturedBeat.minOrNull() ?: 0f)
        assertTrue(
            "Alternating capture must produce a larger QRS excursion on captured beats",
            capturedPeakToPeak > failedPeakToPeak + 0.12f
        )
        }
        assertTrue("Lead fracture is not PMT", !fracture.isPmtScenario())
    }

    @Test
    fun exactPacingFaultSynonymsResolveToImplementedWaveformModes() {''')
edit(test,
'''            "Стимуляция с синтезом (fusion)", "Повреждение электрода (lead fracture)",
            "Стимуляция с Twiddler syndrome", "Нарушение изоляции электрода (insulation failure)"''',
'''            "Стимуляция с синтезом (fusion)",
            "Стимуляция с Twiddler syndrome", "Нарушение изоляции электрода (insulation failure)"''')

gradle = "app/build.gradle.kts"
edit(gradle, "versionCode = 339", "versionCode = 340")
edit(gradle, 'versionName = "1.1.229"', 'versionName = "1.1.230"')

print("Applied intermittent ventricular lead-fracture waveform for 1.1.230")
