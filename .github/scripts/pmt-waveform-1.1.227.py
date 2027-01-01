from pathlib import Path

root = Path("source-project")

def replace(rel, old, new):
    path = root / rel
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"Patch anchor not found in {rel}: {old[:100]!r}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")

replace("app/src/main/java/com/example/ecgsimulator/EcgModels.kt",
'''settings.scenarioPacing !in setOf("Стимуляция с захватом (capture)", "Стимуляция с псевдофузией")''',
'''settings.scenarioPacing !in setOf("Стимуляция с захватом (capture)", "Стимуляция с псевдофузией", "Стимуляция с pacemaker-mediated tachycardia (PMT)")''')

replace("app/src/main/java/com/example/ecgsimulator/EcgRhythmTiming.kt",
'''internal fun pacingQrsCenter(mode: String, dualScenario: Boolean, avDelayMs: Float, rrMs: Float): Float {''',
'''internal const val PMT_VA_CONDUCTION_MS = 300f

internal fun EcgSettings.isPmtScenario(): Boolean =
    hasIndependentPacingSelection(this) && scenarioPacing == "Стимуляция с pacemaker-mediated tachycardia (PMT)"

internal fun EcgSettings.pmtReentryTiming(): PmtReentryTiming? {
    if (!isPmtScenario() || activePacingMode(this) != "DDD") return null
    val avDelay = pacingAvDelay.coerceIn(80f, 300f)
    val cycleLength = PMT_VA_CONDUCTION_MS + avDelay
    val qrsPhase = pacingQrsCenter("DDD", true, avDelay, cycleLength)
    return pmtReentryTiming(avDelay, pacingPvarp, PMT_VA_CONDUCTION_MS, qrsPhase)
}

internal fun EcgSettings.isPmtReentryActive(): Boolean {
    val timing = pmtReentryTiming() ?: return false
    return !timing.retrogradePBlockedByPvarp &&
        ventricularOutputAmplitude >= 1.0f && atrialSensitivity <= 3.0f
}

internal fun pacingQrsCenter(mode: String, dualScenario: Boolean, avDelayMs: Float, rrMs: Float): Float {''')

replace("app/src/main/java/com/example/ecgsimulator/EcgScenarioEngineAdapters.kt",
'''internal fun waveformCycleRate(settings: EcgSettings): Float = when {
    settings.rhythm in PACING_RHYTHMS -> settings.pacingRate''',
'''internal fun waveformCycleRate(settings: EcgSettings): Float = when {
    settings.isPmtReentryActive() -> settings.pmtReentryTiming()!!.rateBpm
    settings.isPmtScenario() -> settings.pacingRate
    settings.rhythm in PACING_RHYTHMS -> settings.pacingRate''')

replace("app/src/main/java/com/example/ecgsimulator/EcgScenarioEngineAdapters.kt",
'''        settings.hasCompleteAvBlock() -> if (hasIndependentPacingSelection(settings)) settings.pacingRate else settings.completeBlockVentricularRate
        conduction == "AV-блокада II — 2:1"''',
'''        settings.isPmtReentryActive() -> settings.pmtReentryTiming()!!.rateBpm
        settings.isPmtScenario() -> settings.pacingRate
        settings.hasCompleteAvBlock() -> if (hasIndependentPacingSelection(settings)) settings.pacingRate else settings.completeBlockVentricularRate
        conduction == "AV-блокада II — 2:1"''')

replace("app/src/main/java/com/example/ecgsimulator/EcgScenarioEngineAdapters.kt",
'''"Стимуляция с интерференцией (oversensing)"
        )''',
'''"Стимуляция с интерференцией (oversensing)", "Стимуляция с pacemaker-mediated tachycardia (PMT)"
        )''')

replace("app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt",
'''    val pacingPseudofusion = independentPacing && s.scenarioPacing == "Стимуляция с псевдофузией"
    val independentPacingFault''',
'''    val pacingPseudofusion = independentPacing && s.scenarioPacing == "Стимуляция с псевдофузией"
    val pacingPmt = independentPacing && s.scenarioPacing == "Стимуляция с pacemaker-mediated tachycardia (PMT)"
    val independentPacingFault''')

replace("app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt",
'''    val atrialPaced = !independentPacingFault && (s.rhythm == EcgRhythmKeys.ATRIAL_PACING ||''',
'''    val atrialPaced = !independentPacingFault && !pacingPmt && (s.rhythm == EcgRhythmKeys.ATRIAL_PACING ||''')

replace("app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt",
'''    val dualPaced = !pacingPseudofusion && dualScenario && pacingMode in PACING_DUAL_MODES''',
'''    val dualPaced = !pacingPseudofusion && !pacingPmt && dualScenario && pacingMode in PACING_DUAL_MODES''')

replace("app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt",
'''    val ventricularIntrinsicSensed = s.ventricularSensitivity <= 2.5f && !pacingFault''',
'''    val ventricularIntrinsicSensed = s.ventricularSensitivity <= 2.5f && !pacingFault && !pacingPmt''')

replace("app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt",
'''        atrialPaced || dualPaced -> 0.30f
        avnrt -> 0.515f''',
'''        atrialPaced || dualPaced -> 0.30f
        context.settings.isPmtScenario() -> {
            val qrsPhase = ventricularQrsPhase(s, beatNo) ?: 0.53f
            val vaPhase = PMT_VA_CONDUCTION_MS / rrMs
            (qrsPhase + vaPhase) % 1f
        }
        avnrt -> 0.515f''')

replace("app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt",
'''        avnrt || avrt || junctionalRhythm -> retrogradePolarity''',
'''        avnrt || avrt || junctionalRhythm || s.isPmtScenario() -> retrogradePolarity''')

replace("app/src/test/java/com/example/ecgsimulator/PacingModesWaveformTest.kt",
'''            "Стимуляция с синтезом (fusion)",
            "Стимуляция с pacemaker-mediated tachycardia (PMT)", "Повреждение электрода (lead fracture)"''',
'''            "Стимуляция с синтезом (fusion)", "Повреждение электрода (lead fracture)"''')

test_path = root / "app/src/test/java/com/example/ecgsimulator/PacingModesWaveformTest.kt"
test = test_path.read_text(encoding="utf-8")
marker = '''    @Test
    fun exactPacingFaultSynonymsResolveToImplementedWaveformModes()'''
if marker not in test or "pmtScenarioBuildsDddReentryLoopAndPvarpTerminatesIt" in test:
    raise SystemExit("PMT regression-test insertion anchor invalid")
method = '''    @Test
    fun pmtScenarioBuildsDddReentryLoopAndPvarpTerminatesIt() {
        val active = EcgSettings(
            scenarioPacing = "Стимуляция с pacemaker-mediated tachycardia (PMT)",
            pacingMode = "DDD",
            pacingAvDelay = 150f,
            pacingPvarp = 250f,
            atrialSensitivity = 3f,
            ventricularOutputAmplitude = 3.5f
        ).normalized()
        assertTrue(active.isPmtScenario())
        assertTrue(active.isPmtReentryActive())
        assertEquals(133.33333f, waveformCycleRate(active), 0.01f)
        assertEquals(133.33333f, displayedHeartRate(active), 0.01f)
        val timing = active.pmtReentryTiming()!!
        val retrogradePTime = timing.retrogradeAtrialPhase * timing.cycleLengthMs
        assertEquals(timing.ventricularQrsPhase * timing.cycleLengthMs,
            retrogradePTime + timing.avDelayMs, 0.02f)

        for (lead in allLeads) {
            for (beat in 0..5) {
                for (phase in listOf(0f, 0.18f, 0.30f, 0.512f, 0.53f, 0.70f, 0.90f)) {
                    assertTrue("Non-finite PMT waveform lead=$lead beat=$beat phase=$phase",
                        ecgWave(phase, active, lead, false, false, beat).isFinite())
                }
            }
        }
        assertTrue(scenarioOptionHasWaveformSupport(5, "Стимуляция с pacemaker-mediated tachycardia (PMT)"))
        val lowV = active.copy(ventricularOutputAmplitude = 1f)
        val highV = active.copy(ventricularOutputAmplitude = 5f)
        val vSpikePhase = timing.ventricularQrsPhase - 0.018f
        val vDelta = ecgWave(vSpikePhase, highV, "II", false, false, 0) -
            ecgWave(vSpikePhase, lowV, "II", false, false, 0)
        assertEquals((5f - 1f) / AMPLITUDE_REFERENCE * VENTRICULAR_SPIKE_BASE, vDelta, 0.0002f)
        val lowA = active.copy(atrialOutputAmplitude = 1f)
        val highA = active.copy(atrialOutputAmplitude = 5f)
        val aDelta = ecgWave(0.275f, highA, "II", false, false, 0) -
            ecgWave(0.275f, lowA, "II", false, false, 0)
        assertEquals("PMT senses retrograde P; it must not add an atrial pace", 0f, aDelta, 0.0002f)

        val blocked = active.copy(pacingPvarp = 350f).normalized()
        assertTrue("PVARP longer than VA must terminate PMT re-entry", !blocked.isPmtReentryActive())
        assertEquals(blocked.pacingRate, waveformCycleRate(blocked), 0.001f)
        val nonDdd = active.copy(pacingMode = "VVI").normalized()
        assertTrue("PMT tracking requires DDD mode", !nonDdd.isPmtReentryActive())
    }

'''
test_path.write_text(test.replace(marker, method + marker, 1), encoding="utf-8")

gradle = root / "app/build.gradle.kts"
g = gradle.read_text(encoding="utf-8")
if 'versionCode = 336' not in g or 'versionName = "1.1.226"' not in g:
    raise SystemExit("Unexpected baseline version")
gradle.write_text(g.replace('versionCode = 336', 'versionCode = 337', 1).replace('versionName = "1.1.226"', 'versionName = "1.1.227"', 1), encoding="utf-8")
(root / "RELEASE_NOTES_1.1.227.md").write_text("""# ECG Simulator 1.1.227 — PMT waveform integration

- Adds a DDD pacemaker-mediated tachycardia teaching waveform.
- Models retrograde P-wave timing, VA conduction, AV tracking, and a visible ventricular pacing spike with captured paced QRS.
- PVARP at or beyond the VA interval blocks retrograde tracking and prevents a sustained PMT loop.
- PMT remains unavailable outside DDD tracking; existing scenarios are unchanged.
""", encoding="utf-8")
print("PMT waveform integration patch applied.")
