from pathlib import Path
ROOT = Path("source-project")
def edit(rel, old, new, count=1):
    p=ROOT/rel
    s=p.read_text()
    n=s.count(old)
    if n != count:
        raise SystemExit(f"{rel}: expected {count} matches, found {n}: {old[:120]!r}")
    p.write_text(s.replace(old,new))

models="app/src/main/java/com/example/ecgsimulator/EcgModels.kt"
edit(models, '"Нарушение изоляции электрода (insulation failure)")) return false', '"Нарушение изоляции электрода (insulation failure)", "Истощение батареи (battery depletion)")) return false')
edit(models, 'settings.isPacemakerSyndromeScenario() || settings.isLeadFractureScenario() || settings.isInsulationFailureScenario() -> "VVI"', 'settings.isPacemakerSyndromeScenario() || settings.isLeadFractureScenario() || settings.isInsulationFailureScenario() || settings.isBatteryDepletionScenario() -> "VVI"')

timing="app/src/main/java/com/example/ecgsimulator/EcgRhythmTiming.kt"
edit(timing, 'internal fun EcgSettings.isInsulationFailureScenario(): Boolean =\\n    hasIndependentPacingSelection(this) && scenarioPacing == "Нарушение изоляции электрода (insulation failure)"', '''internal fun EcgSettings.isInsulationFailureScenario(): Boolean =
    hasIndependentPacingSelection(this) && scenarioPacing == "Нарушение изоляции электрода (insulation failure)"

internal fun EcgSettings.isBatteryDepletionScenario(): Boolean =
    hasIndependentPacingSelection(this) && scenarioPacing == "Истощение батареи (battery depletion)"''')

adapters="app/src/main/java/com/example/ecgsimulator/EcgScenarioEngineAdapters.kt"
edit(adapters, '"Повреждение электрода (lead fracture)", "Нарушение изоляции электрода (insulation failure)"', '"Повреждение электрода (lead fracture)", "Нарушение изоляции электрода (insulation failure)", "Истощение батареи (battery depletion)"')
edit(adapters, 'settings.isPmtScenario() || settings.isPacemakerSyndromeScenario() || settings.isLeadFractureScenario() || settings.isInsulationFailureScenario() -> settings.pacingRate', 'settings.isPmtScenario() || settings.isPacemakerSyndromeScenario() || settings.isLeadFractureScenario() || settings.isInsulationFailureScenario() -> settings.pacingRate\\n    settings.isBatteryDepletionScenario() -> settings.pacingRate.coerceAtMost(65f)', 2)

wave="app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt"
edit(wave, 'val pacingInsulationFailure = independentPacing && s.isInsulationFailureScenario()', '''val pacingInsulationFailure = independentPacing && s.isInsulationFailureScenario()
    // Generic elective-replacement-indicator model: VVI fallback, slower rate,
    // and reduced output reserve. Device-specific ERI behavior varies.
    val pacingBatteryDepletion = independentPacing && s.isBatteryDepletionScenario()
    val batteryOutputScale = if (pacingBatteryDepletion) 0.55f else 1f''')
edit(wave, 'val ventricularOutputAdequate = s.ventricularOutputAmplitude >= 1.0f', 'val ventricularOutputAdequate = s.ventricularOutputAmplitude * batteryOutputScale >= 1.0f')
edit(wave, 'VENTRICULAR_SPIKE_BASE * (s.ventricularOutputAmplitude / AMPLITUDE_REFERENCE)', 'VENTRICULAR_SPIKE_BASE * (s.ventricularOutputAmplitude / AMPLITUDE_REFERENCE) * batteryOutputScale')

test="app/src/test/java/com/example/ecgsimulator/PacingModesWaveformTest.kt"
edit(test, '    @Test\\n    fun exactPacingFaultSynonymsResolveToImplementedWaveformModes() {', '''    @Test
    fun batteryDepletionUsesReducedVviOutputAndEriRate() {
        val settings = EcgSettings(
            rhythm = EcgRhythmKeys.SINUS, pacingMode = "DDD", pacingRate = 70f,
            heartRate = 70f, scenarioPacing = "Истощение батареи (battery depletion)"
        ).normalized()
        assertTrue(scenarioOptionHasWaveformSupport(5, "Истощение батареи (battery depletion)"))
        assertTrue(settings.isBatteryDepletionScenario())
        assertEquals("VVI", activePacingMode(settings))
        assertEquals(65f, waveformCycleRate(settings), 0.001f)
        assertEquals(65f, displayedHeartRate(settings), 0.001f)
        val spikePhase = 0.53f - 0.018f
        val ordinary = settings.copy(scenarioPacing = "Желудочковая стимуляция (VVI)")
        val batterySpike = ecgWave(spikePhase, settings, "II", false, false, 0)
        val ordinarySpike = ecgWave(spikePhase, ordinary, "II", false, false, 0)
        assertTrue("Battery depletion should reduce pacing spike amplitude", batterySpike in 0f..ordinarySpike)
        val lowOutput = settings.copy(ventricularOutputAmplitude = 1.5f)
        val qrsWindow = (0..20).map { 0.48f + it * 0.006f }
        val lowCapture = qrsWindow.map { ecgWave(it, lowOutput, "II", false, false, 0) }
        val normalCapture = qrsWindow.map { ecgWave(it, settings, "II", false, false, 0) }
        val lowExcursion = (lowCapture.maxOrNull() ?: 0f) - (lowCapture.minOrNull() ?: 0f)
        val normalExcursion = (normalCapture.maxOrNull() ?: 0f) - (normalCapture.minOrNull() ?: 0f)
        assertTrue("Insufficient reserve should cause loss of paced capture", normalExcursion > lowExcursion + 0.12f)
        for (lead in allLeads) for (phase in samplePhases) {
            assertTrue("Non-finite battery-depletion signal", ecgWave(phase, settings, lead, false, false, 0).isFinite())
        }
        assertTrue("Battery depletion is distinct from insulation failure", !settings.isInsulationFailureScenario())
    }

    @Test
    fun exactPacingFaultSynonymsResolveToImplementedWaveformModes() {''')

gradle="app/build.gradle.kts"
edit(gradle, "versionCode = 341", "versionCode = 342")
edit(gradle, 'versionName = "1.1.231"', 'versionName = "1.1.232"')
print("Applied battery-depletion model for 1.1.232")
