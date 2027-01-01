from pathlib import Path
ROOT = Path("source-project")
def edit(rel, old, new, count=1):
    p=ROOT/rel
    s=p.read_text()
    n=s.count(old)
    if n != count:
        raise SystemExit(f"{rel}: expected {count} matches, found {n}: {old[:100]!r}")
    p.write_text(s.replace(old,new))

models="app/src/main/java/com/example/ecgsimulator/EcgModels.kt"
edit(models, '"Повреждение электрода (lead fracture)")) return false', '"Повреждение электрода (lead fracture)", "Нарушение изоляции электрода (insulation failure)")) return false')
edit(models, 'settings.isPacemakerSyndromeScenario() || settings.isLeadFractureScenario() -> "VVI"', 'settings.isPacemakerSyndromeScenario() || settings.isLeadFractureScenario() || settings.isInsulationFailureScenario() -> "VVI"')

timing="app/src/main/java/com/example/ecgsimulator/EcgRhythmTiming.kt"
edit(timing, 'internal fun EcgSettings.isLeadFractureScenario(): Boolean =\n    hasIndependentPacingSelection(this) && scenarioPacing == "Повреждение электрода (lead fracture)"', '''internal fun EcgSettings.isLeadFractureScenario(): Boolean =
    hasIndependentPacingSelection(this) && scenarioPacing == "Повреждение электрода (lead fracture)"

internal fun EcgSettings.isInsulationFailureScenario(): Boolean =
    hasIndependentPacingSelection(this) && scenarioPacing == "Нарушение изоляции электрода (insulation failure)"''')

adapters="app/src/main/java/com/example/ecgsimulator/EcgScenarioEngineAdapters.kt"
edit(adapters, '"Стимуляция с pacemaker syndrome", "Повреждение электрода (lead fracture)"', '"Стимуляция с pacemaker syndrome", "Повреждение электрода (lead fracture)", "Нарушение изоляции электрода (insulation failure)"')
edit(adapters, 'settings.isPmtScenario() || settings.isPacemakerSyndromeScenario() || settings.isLeadFractureScenario()', 'settings.isPmtScenario() || settings.isPacemakerSyndromeScenario() || settings.isLeadFractureScenario() || settings.isInsulationFailureScenario()', 2)

wave="app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt"
edit(wave, 'val pacingLeadFracture = independentPacing && s.isLeadFractureScenario()', '''val pacingLeadFracture = independentPacing && s.isLeadFractureScenario()
    // Insulation failure: intermittent lead-noise oversensing inhibits ventricular output.
    // This differs from lead fracture, where a pulse is delivered but capture fails.
    val pacingInsulationFailure = independentPacing && s.isInsulationFailureScenario()''')
edit(wave, 'val pacingPulsePresent = when {\n        pacingOutputFailure -> false', '''val insulationNoiseInhibits = pacingInsulationFailure && Math.floorMod(beatNo, 3) == 1
    val pacingPulsePresent = when {
        pacingInsulationFailure -> !insulationNoiseInhibits
        pacingOutputFailure -> false''')
edit(wave, 'val pacingCapturePresent = !pacingNonCapture && !pacingOutputFailure &&', 'val pacingCapturePresent = !pacingNonCapture && !pacingOutputFailure && !(pacingInsulationFailure && insulationNoiseInhibits) &&')
edit(wave, '(!(ventricularDemandOutput && ventricularIntrinsicSensed) || pacingPseudofusion)) || (pacingFault && pacingPulsePresent)', '(!(ventricularDemandOutput && ventricularIntrinsicSensed) || pacingPseudofusion) && pacingPulsePresent) || (pacingFault && pacingPulsePresent)')
edit(wave, 'ventricularPacingAllowed && !(ventricularDemandOutput && ventricularIntrinsicSensed)) ||', 'ventricularPacingAllowed && !(ventricularDemandOutput && ventricularIntrinsicSensed) && !insulationNoiseInhibits) ||')
edit(wave, 'val ventricularIntrinsicSensed = s.ventricularSensitivity <= 2.5f && !pacingFault && !pacingPmt', 'val ventricularIntrinsicSensed = s.ventricularSensitivity <= 2.5f && !pacingFault && !pacingPmt && !pacingInsulationFailure')
edit(wave, 'val osbornWave = if (hypothermia) gaussian(qrsCenter + 0.055f, 0.012f, osbornAmplitude) else 0f\n    return atrial +', '''val osbornWave = if (hypothermia) gaussian(qrsCenter + 0.055f, 0.012f, osbornAmplitude) else 0f
    // Intermittent deterministic high-frequency lead-noise burst.
    val insulationNoise = if (pacingInsulationFailure && Math.floorMod(beatNo, 3) == 1 && phase in 0.30f..0.46f) {
        val leadScale = if (lead == "II" || lead == "V1" || lead == "V2") 1.0f else 0.65f
        leadScale * (0.20f * sin((phase - 0.30f) * 520f) + 0.10f * sin((phase - 0.30f) * 910f))
    } else 0f
    return atrial + insulationNoise +''')

test="app/src/test/java/com/example/ecgsimulator/PacingModesWaveformTest.kt"
edit(test, '"Стимуляция с Twiddler syndrome", "Нарушение изоляции электрода (insulation failure)"', '"Стимуляция с Twiddler syndrome"')
edit(test, '    @Test\n    fun exactPacingFaultSynonymsResolveToImplementedWaveformModes() {', '''    @Test
    fun insulationFailureProducesLeadNoiseAndIntermittentInhibition() {
        val settings = EcgSettings(
            rhythm = EcgRhythmKeys.SINUS, pacingMode = "DDD", pacingRate = 70f,
            heartRate = 70f, scenarioPacing = "Нарушение изоляции электрода (insulation failure)"
        ).normalized()
        assertTrue(scenarioOptionHasWaveformSupport(5, "Нарушение изоляции электрода (insulation failure)"))
        assertTrue(settings.isInsulationFailureScenario())
        assertEquals("VVI", activePacingMode(settings))
        val phases = (0..32).map { 0.30f + it * 0.005f }
        val noiseEnergy = phases.sumOf { phase ->
            kotlin.math.abs((ecgWave(phase, settings, "II", false, false, 1) - ecgWave(phase, settings, "II", false, false, 0)).toDouble())
        }
        assertTrue("Intermittent lead noise should alter the waveform", noiseEnergy > 0.5)
        for (lead in allLeads) for (beat in 0..5) for (phase in samplePhases) {
            assertTrue("Non-finite insulation-failure signal", ecgWave(phase, settings, lead, false, false, beat).isFinite())
        }
        assertTrue("Insulation failure must not be classified as lead fracture", !settings.isLeadFractureScenario())
    }

    @Test
    fun exactPacingFaultSynonymsResolveToImplementedWaveformModes() {''')

gradle="app/build.gradle.kts"
edit(gradle, "versionCode = 340", "versionCode = 341")
edit(gradle, 'versionName = "1.1.230"', 'versionName = "1.1.231"')
print("Applied insulation-failure model for 1.1.231")
