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
'''settings.scenarioPacing !in setOf("Стимуляция с захватом (capture)", "Стимуляция с псевдофузией", "Стимуляция с pacemaker-mediated tachycardia (PMT)")''',
'''settings.scenarioPacing !in setOf("Стимуляция с захватом (capture)", "Стимуляция с псевдофузией", "Стимуляция с pacemaker-mediated tachycardia (PMT)", "Стимуляция с pacemaker syndrome")''')
edit(models,
'''internal fun activePacingMode(settings: EcgSettings): String =
    canonicalPacingMode(settings.scenarioPacing) ?: settings.pacingMode''',
'''internal fun activePacingMode(settings: EcgSettings): String = when {
    settings.isPacemakerSyndromeScenario() -> "VVI"
    else -> canonicalPacingMode(settings.scenarioPacing) ?: settings.pacingMode
}''')

adapters = "app/src/main/java/com/example/ecgsimulator/EcgScenarioEngineAdapters.kt"
edit(adapters,
'''internal fun waveformCycleRate(settings: EcgSettings): Float = when {
    settings.isPmtReentryActive() -> settings.pmtReentryTiming()!!.rateBpm
    settings.isPmtScenario() -> settings.pacingRate''',
'''internal fun waveformCycleRate(settings: EcgSettings): Float = when {
    settings.isPmtReentryActive() -> settings.pmtReentryTiming()!!.rateBpm
    settings.isPmtScenario() || settings.isPacemakerSyndromeScenario() -> settings.pacingRate''')
edit(adapters,
'''    val selected = when {
        settings.isPmtReentryActive() -> settings.pmtReentryTiming()!!.rateBpm
        settings.isPmtScenario() -> settings.pacingRate''',
'''    val selected = when {
        settings.isPmtReentryActive() -> settings.pmtReentryTiming()!!.rateBpm
        settings.isPmtScenario() || settings.isPacemakerSyndromeScenario() -> settings.pacingRate''')
edit(adapters,
'''            "Стимуляция с интерференцией (oversensing)", "Стимуляция с pacemaker-mediated tachycardia (PMT)"
        )''',
'''            "Стимуляция с интерференцией (oversensing)", "Стимуляция с pacemaker-mediated tachycardia (PMT)",
            "Стимуляция с pacemaker syndrome"
        )''')

timing = "app/src/main/java/com/example/ecgsimulator/EcgRhythmTiming.kt"
edit(timing,
'''internal const val PMT_VA_CONDUCTION_MS = 300f

internal fun EcgSettings.isPmtScenario():''',
'''internal const val PMT_VA_CONDUCTION_MS = 300f
// Representative retrograde VA interval for the VVI-paced teaching pattern.
// Unlike PMT, the retrograde P is not tracked and cannot trigger another pace.
internal const val PACEMAKER_SYNDROME_VA_CONDUCTION_MS = 250f

internal fun EcgSettings.isPacemakerSyndromeScenario(): Boolean =
    hasIndependentPacingSelection(this) && scenarioPacing == "Стимуляция с pacemaker syndrome"

internal fun EcgSettings.isPmtScenario():''')

wave = "app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt"
edit(wave,
'''        context.settings.isPmtScenario() -> {
            val qrsPhase = ventricularQrsPhase(s, beatNo) ?: 0.53f
            val vaPhase = PMT_VA_CONDUCTION_MS / rrMs
            (qrsPhase + vaPhase) % 1f
        }
        avnrt''',
'''        context.settings.isPmtScenario() -> {
            val qrsPhase = ventricularQrsPhase(s, beatNo) ?: 0.53f
            val vaPhase = PMT_VA_CONDUCTION_MS / rrMs
            (qrsPhase + vaPhase) % 1f
        }
        context.settings.isPacemakerSyndromeScenario() -> {
            val qrsPhase = ventricularQrsPhase(s, beatNo) ?: 0.53f
            (qrsPhase + PACEMAKER_SYNDROME_VA_CONDUCTION_MS / rrMs) % 1f
        }
        avnrt''')
edit(wave,
'''        avnrt || avrt || junctionalRhythm || s.isPmtScenario() -> retrogradePolarity''',
'''        avnrt || avrt || junctionalRhythm || s.isPmtScenario() || s.isPacemakerSyndromeScenario() -> retrogradePolarity''')

test = "app/src/test/java/com/example/ecgsimulator/PacingModesWaveformTest.kt"
edit(test,
'''    @Test
    fun exactPacingFaultSynonymsResolveToImplementedWaveformModes() {''',
'''    @Test
    fun pacemakerSyndromeUsesVviPacingWithUntrackedRetrogradeP() {
        val syndrome = EcgSettings(
            rhythm = EcgRhythmKeys.SINUS,
            pacingMode = "DDD", // scenario must explicitly enforce non-tracking VVI
            pacingRate = 70f,
            heartRate = 70f,
            scenarioPacing = "Стимуляция с pacemaker syndrome"
        ).normalized()
        val ordinaryVvi = syndrome.copy(scenarioPacing = "VVI", pacingMode = "VVI")
        assertTrue(scenarioOptionHasWaveformSupport(5, "Стимуляция с pacemaker syndrome"))
        assertTrue(syndrome.isPacemakerSyndromeScenario())
        assertTrue(hasIndependentPacingSelection(syndrome))
        assertEquals("VVI", activePacingMode(syndrome))
        assertEquals(70f, waveformCycleRate(syndrome), 0.001f)
        assertEquals(70f, displayedHeartRate(syndrome), 0.001f)
        assertTrue("Pacemaker syndrome must not be PMT", !syndrome.isPmtScenario())

        val rrMs = 60000f / syndrome.pacingRate
        val qrsPhase = 0.53f
        val retrogradePPhase = (qrsPhase + PACEMAKER_SYNDROME_VA_CONDUCTION_MS / rrMs) % 1f
        val spikePhase = qrsPhase - 0.018f
        for (lead in allLeads) {
            for (beatNo in 0..5) {
                for (phase in samplePhases) {
                    val signal = ecgWave(phase, syndrome, lead, false, false, beatNo)
                    assertTrue("Non-finite pacemaker-syndrome signal: lead=$lead beat=$beatNo phase=$phase", signal.isFinite())
                }
                assertEquals(
                    "Syndrome must retain the VVI ventricular pacing spike in $lead",
                    ecgWave(spikePhase, ordinaryVvi, lead, false, false, beatNo),
                    ecgWave(spikePhase, syndrome, lead, false, false, beatNo),
                    0.00002f
                )
            }
        }
        // VVI has no atrial output: changing atrial output cannot alter this trace.
        val highAtrialOutput = syndrome.copy(atrialOutputAmplitude = 5f)
        assertEquals(
            0f,
            ecgWave(0.30f, highAtrialOutput, "II", false, false, 0) -
                ecgWave(0.30f, syndrome, "II", false, false, 0),
            0.00002f
        )
        val pDeltaII = ecgWave(retrogradePPhase, syndrome, "II", false, false, 0) -
            ecgWave(retrogradePPhase, ordinaryVvi, "II", false, false, 0)
        assertTrue("Retrograde P must follow the paced QRS", retrogradePPhase > qrsPhase)
        assertTrue("Retrograde P should be negative in lead II", pDeltaII < 0f)
    }

    @Test
    fun exactPacingFaultSynonymsResolveToImplementedWaveformModes() {''')
edit(test,
'''            "Стимуляция с синтезом (fusion)", "Повреждение электрода (lead fracture)"''',
'''            "Стимуляция с синтезом (fusion)", "Повреждение электрода (lead fracture)",
            "Стимуляция с Twiddler syndrome", "Нарушение изоляции электрода (insulation failure)"''')

gradle = "app/build.gradle.kts"
edit(gradle, "versionCode = 338", "versionCode = 339")
edit(gradle, 'versionName = "1.1.228"', 'versionName = "1.1.229"')

print("Applied pacemaker-syndrome VVI waveform changes for 1.1.229")
