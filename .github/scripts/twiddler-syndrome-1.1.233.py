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
    '"Нарушение изоляции электрода (insulation failure)")) return false',
    '"Нарушение изоляции электрода (insulation failure)", "Стимуляция с Twiddler syndrome")) return false')
edit(models,
    'settings.isLeadFractureScenario() || settings.isInsulationFailureScenario() -> "VVI"',
    'settings.isLeadFractureScenario() || settings.isInsulationFailureScenario() || settings.isTwiddlerScenario() -> "VVI"')

timing = "app/src/main/java/com/example/ecgsimulator/EcgRhythmTiming.kt"
edit(timing,
    'internal fun EcgSettings.isInsulationFailureScenario(): Boolean =\n    hasIndependentPacingSelection(this) && scenarioPacing == "Нарушение изоляции электрода (insulation failure)"\n',
    'internal fun EcgSettings.isInsulationFailureScenario(): Boolean =\n    hasIndependentPacingSelection(this) && scenarioPacing == "Нарушение изоляции электрода (insulation failure)"\n\ninternal fun EcgSettings.isTwiddlerScenario(): Boolean =\n    hasIndependentPacingSelection(this) && scenarioPacing == "Стимуляция с Twiddler syndrome"\n')
adapters = "app/src/main/java/com/example/ecgsimulator/EcgScenarioEngineAdapters.kt"
edit(adapters,
    'settings.isLeadFractureScenario() || settings.isInsulationFailureScenario() -> settings.pacingRate',
    'settings.isLeadFractureScenario() || settings.isInsulationFailureScenario() || settings.isTwiddlerScenario() -> settings.pacingRate',
    count=2)

wave = "app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt"
edit(wave,
    '    val pacingInsulationFailure = independentPacing && s.isInsulationFailureScenario()\n',
    '    val pacingInsulationFailure = independentPacing && s.isInsulationFailureScenario()\n    // Twiddler syndrome: unstable lead position causes intermittent capture loss;\n    // the generator continues to emit pacing artifacts. ECG alone cannot identify rotation.\n    val pacingTwiddler = independentPacing && s.isTwiddlerScenario()\n    val pacingTwiddlerNonCapture = pacingTwiddler && Math.floorMod(beatNo, 4) == 2\n')
edit(wave,
    '    val pacingNonCapture = pacingFaultMode == "Потеря захвата стимулятора" ||\n        (pacingLeadFracture && Math.floorMod(beatNo, 2) == 0)',
    '    val pacingNonCapture = pacingFaultMode == "Потеря захвата стимулятора" ||\n        (pacingLeadFracture && Math.floorMod(beatNo, 2) == 0) || pacingTwiddlerNonCapture')
edit(wave,
    'val pacingFault = pacingNonCapture || pacingOutputFailure || pacingUndersensing || pacingOversensing || pacingLeadFracture',
    'val pacingFault = pacingNonCapture || pacingOutputFailure || pacingUndersensing || pacingOversensing || pacingLeadFracture || pacingTwiddler')

test = "app/src/test/java/com/example/ecgsimulator/PacingModesWaveformTest.kt"
edit(test,
    '        val notYetModeled = listOf(\n            "Стимуляция с Twiddler syndrome"\n        )',
    '        val notYetModeled = emptyList<String>()')
test_body = '''    @Test
    fun twiddlerSyndromeShowsIntermittentCaptureLossWithPersistentPacingArtifacts() {
        val settings = EcgSettings(
            rhythm = EcgRhythmKeys.SINUS,
            pacingMode = "DDD",
            pacingRate = 70f,
            heartRate = 70f,
            ventricularOutputAmplitude = 3.5f,
            scenarioPacing = "Стимуляция с Twiddler syndrome"
        ).normalized()
        assertTrue(scenarioOptionHasWaveformSupport(5, "Стимуляция с Twiddler syndrome"))
        assertTrue(settings.isTwiddlerScenario())
        assertTrue(hasIndependentPacingSelection(settings))
        assertEquals("VVI", activePacingMode(settings))
        assertEquals(70f, waveformCycleRate(settings), 0.001f)
        val lowOutput = settings.copy(ventricularOutputAmplitude = 0.5f)
        val spikePhase = 0.53f - 0.018f
        for (lead in allLeads) {
            for (beatNo in 0..7) {
                for (phase in samplePhases) {
                    assertTrue("Non-finite Twiddler signal: lead=$lead beat=$beatNo phase=$phase",
                        ecgWave(phase, settings, lead, false, false, beatNo).isFinite())
                }
                val spikeDelta = ecgWave(spikePhase, settings, lead, false, false, beatNo) -
                    ecgWave(spikePhase, lowOutput, lead, false, false, beatNo)
                assertEquals("Twiddler must retain a pacing artifact on every cycle in $lead",
                    (3.5f - 0.5f) / AMPLITUDE_REFERENCE * VENTRICULAR_SPIKE_BASE,
                    spikeDelta, 0.0002f)
            }
        }
        val qrsWindow = (0..20).map { 0.48f + it * 0.006f }
        fun excursion(beat: Int): Float {
            val values = qrsWindow.map { ecgWave(it, settings, "II", false, false, beat) }
            return (values.maxOrNull() ?: 0f) - (values.minOrNull() ?: 0f)
        }
        val failedCapture = excursion(2)
        val capturedBeat = excursion(1)
        assertTrue("Twiddler intermittent loss of capture must reduce QRS excursion",
            capturedBeat > failedCapture + 0.12f)
        assertTrue("A later beat should regain capture", excursion(3) > failedCapture + 0.12f)
        assertTrue("Twiddler is distinct from lead fracture", !settings.isLeadFractureScenario())
        assertTrue("Twiddler is distinct from insulation failure", !settings.isInsulationFailureScenario())
    }

'''
edit(test,
    '    @Test\n    fun exactPacingFaultSynonymsResolveToImplementedWaveformModes()',
    test_body + '    @Test\n    fun exactPacingFaultSynonymsResolveToImplementedWaveformModes()')
gradle = "app/build.gradle.kts"
edit(gradle, "versionCode = 342", "versionCode = 343")
edit(gradle, 'versionName = "1.1.232"', 'versionName = "1.1.233"')
print("Applied Twiddler syndrome educational waveform for 1.1.233")
