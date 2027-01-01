# Trigger CI after workflow registration.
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
edit(models, '"Истощение батареи (battery depletion)")) return false',
     '"Истощение батареи (battery depletion)", "Электромагнитные помехи (EMI)")) return false')
edit(models, 'settings.isPacemakerSyndromeScenario() || settings.isLeadFractureScenario() || settings.isInsulationFailureScenario() || settings.isBatteryDepletionScenario() -> "VVI"',
     'settings.isPacemakerSyndromeScenario() || settings.isLeadFractureScenario() || settings.isInsulationFailureScenario() || settings.isBatteryDepletionScenario() || settings.isElectromagneticInterferenceScenario() -> "VVI"')

timing = "app/src/main/java/com/example/ecgsimulator/EcgRhythmTiming.kt"
edit(timing, 'internal fun EcgSettings.isBatteryDepletionScenario(): Boolean =\n    hasIndependentPacingSelection(this) && scenarioPacing == "Истощение батареи (battery depletion)"',
     'internal fun EcgSettings.isBatteryDepletionScenario(): Boolean =\n    hasIndependentPacingSelection(this) && scenarioPacing == "Истощение батареи (battery depletion)"\n\ninternal fun EcgSettings.isElectromagneticInterferenceScenario(): Boolean =\n    hasIndependentPacingSelection(this) && scenarioPacing == "Электромагнитные помехи (EMI)"')

adapters = "app/src/main/java/com/example/ecgsimulator/EcgScenarioEngineAdapters.kt"
edit(adapters, '"Нарушение изоляции электрода (insulation failure)", "Истощение батареи (battery depletion)"',
     '"Нарушение изоляции электрода (insulation failure)", "Истощение батареи (battery depletion)", "Электромагнитные помехи (EMI)"')
edit(adapters, 'settings.isBatteryDepletionScenario() -> settings.pacingRate.coerceAtMost(65f)',
     'settings.isBatteryDepletionScenario() -> settings.pacingRate.coerceAtMost(65f)\n    settings.isElectromagneticInterferenceScenario() -> settings.pacingRate', 2)

wave = "app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt"
edit(wave, 'val pacingBatteryDepletion = independentPacing && s.isBatteryDepletionScenario()',
     'val pacingBatteryDepletion = independentPacing && s.isBatteryDepletionScenario()\n    // EMI produces continuous mains-frequency artifact and intermittent oversensing inhibition.\n    val pacingEmi = independentPacing && s.isElectromagneticInterferenceScenario()')
edit(wave, 'val insulationNoiseInhibits = pacingInsulationFailure && Math.floorMod(beatNo, 3) == 1',
     'val insulationNoiseInhibits = pacingInsulationFailure && Math.floorMod(beatNo, 3) == 1\\n    val emiInhibits = pacingEmi && Math.floorMod(beatNo, 4) == 2')
edit(wave, 'val pacingPulsePresent = when {\\n        pacingInsulationFailure -> !insulationNoiseInhibits',
     'val pacingPulsePresent = when {\\n        pacingEmi -> !emiInhibits\\n        pacingInsulationFailure -> !insulationNoiseInhibits')
edit(wave, 'val pacingCapturePresent = !pacingNonCapture && !pacingOutputFailure && !(pacingInsulationFailure && insulationNoiseInhibits) &&',
     'val pacingCapturePresent = !pacingNonCapture && !pacingOutputFailure && !(pacingInsulationFailure && insulationNoiseInhibits) &&\\n        !(pacingEmi && emiInhibits) &&')
edit(wave, 'val insulationNoise = if (pacingInsulationFailure && Math.floorMod(beatNo, 3) == 1 && p in 0.30f..0.46f) {',
     'val emiNoise = if (pacingEmi) {\n        val rate = waveformCycleRate(s).coerceIn(30f, 180f)\n        val mainsCyclesPerBeat = 50f * 60f / rate\n        val leadScale = when (lead) { "II", "V1", "V2" -> 1.0f; "aVR" -> 0.72f; else -> 0.85f }\n        leadScale * (0.075f * sin(p * 2f * PI.toFloat() * mainsCyclesPerBeat) + 0.018f * sin(p * 2f * PI.toFloat() * mainsCyclesPerBeat * 2f))\n    } else 0f\n    val insulationNoise = if (pacingInsulationFailure && Math.floorMod(beatNo, 3) == 1 && p in 0.30f..0.46f) {')
edit(wave, 'return atrial + insulationNoise + (qrs +', 'return atrial + emiNoise + insulationNoise + (qrs +')

test = "app/src/test/java/com/example/ecgsimulator/PacingModesWaveformTest.kt"
edit(test, '    @Test\n    fun exactPacingFaultSynonymsResolveToImplementedWaveformModes() {',
'''    @Test
    fun electromagneticInterferenceAddsMainsArtifactAndIntermittentlyInhibitsPacing() {
        val settings = EcgSettings(
            rhythm = EcgRhythmKeys.SINUS, pacingMode = "DDD", pacingRate = 70f,
            heartRate = 70f, scenarioPacing = "Электромагнитные помехи (EMI)"
        ).normalized()
        assertTrue(scenarioOptionHasWaveformSupport(5, "Электромагнитные помехи (EMI)"))
        assertTrue(settings.isElectromagneticInterferenceScenario())
        assertEquals("VVI", activePacingMode(settings))
        val phase = 0.34f
        val clean = settings.copy(scenarioPacing = "Желудочковая стимуляция (VVI)")
        val interference = ecgWave(phase, settings, "II", false, false, 0)
        val baseline = ecgWave(phase, clean, "II", false, false, 0)
        assertTrue("EMI should add a visible mains-frequency artifact", kotlin.math.abs(interference - baseline) > 0.015f)
        val phases = (0..80).map { it / 100f }
        val deltas = phases.map { ecgWave(it, settings, "II", false, false, 0) - ecgWave(it, clean, "II", false, false, 0) }
        assertTrue("EMI should be oscillatory, not a single QRS-shaped event", deltas.maxOrNull()!! > 0.04f && deltas.minOrNull()!! < -0.04f)
        val spikePhase = 0.53f - 0.018f
        val delivered = ecgWave(spikePhase, settings, "II", false, false, 0) - ecgWave(spikePhase, settings.copy(scenarioPacing = "Синусовый ритм"), "II", false, false, 0)
        val inhibited = ecgWave(spikePhase, settings, "II", false, false, 2) - ecgWave(spikePhase, settings.copy(scenarioPacing = "Синусовый ритм"), "II", false, false, 2)
        assertTrue("EMI should inhibit a demand pace on selected beats", delivered > inhibited + 0.1f)
        for (lead in allLeads) for (beat in 0..5) for (p in samplePhases) {
            assertTrue("Non-finite EMI waveform", ecgWave(p, settings, lead, false, false, beat).isFinite())
        }
        assertTrue("EMI remains distinct from lead insulation failure", !settings.isInsulationFailureScenario())
    }

    @Test
    fun exactPacingFaultSynonymsResolveToImplementedWaveformModes() {''')
gradle = "app/build.gradle.kts"
edit(gradle, "versionCode = 342", "versionCode = 343")
edit(gradle, 'versionName = "1.1.232"', 'versionName = "1.1.233"')
print("Applied EMI waveform for 1.1.233")
