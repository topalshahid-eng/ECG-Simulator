from pathlib import Path
ROOT = Path("source-project")
def edit(rel, old, new, count=1):
    p = ROOT / rel
    s = p.read_text()
    n = s.count(old)
    if n != count:
        raise SystemExit(f"{rel}: expected {count} matches, found {n}: {old[:120]!r}")
    p.write_text(s.replace(old, new))

models = "app/src/main/java/com/example/ecgsimulator/EcgModels.kt"
edit(models, '"Электромагнитные помехи (EMI)")) return false',
     '"Электромагнитные помехи (EMI)", "Стимуляция с inappropriate inhibition")) return false')
edit(models, 'settings.isElectromagneticInterferenceScenario() -> "VVI"',
     'settings.isElectromagneticInterferenceScenario() || settings.scenarioPacing == "Стимуляция с inappropriate inhibition" -> "VVI"')

adapters = "app/src/main/java/com/example/ecgsimulator/EcgScenarioEngineAdapters.kt"
edit(adapters, '"Стимуляция с интерференцией (oversensing)", "Стимуляция с pacemaker-mediated tachycardia (PMT)"',
     '"Стимуляция с интерференцией (oversensing)", "Стимуляция с inappropriate inhibition", "Стимуляция с pacemaker-mediated tachycardia (PMT)")

wave = "app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt"
edit(wave, 'val pacingEmi = independentPacing && s.isElectromagneticInterferenceScenario()',
     'val pacingEmi = independentPacing && s.isElectromagneticInterferenceScenario()\n    // Inappropriate inhibition is a false-sensed event without an EMI artifact.\n    val pacingInappropriateInhibition = independentPacing && s.scenarioPacing == "Стимуляция с inappropriate inhibition"')
edit(wave, 'val pacingFault = pacingNonCapture || pacingOutputFailure || pacingUndersensing || pacingOversensing || pacingLeadFracture',
     'val pacingFault = pacingNonCapture || pacingOutputFailure || pacingUndersensing || pacingOversensing || pacingLeadFracture || pacingInappropriateInhibition')
edit(wave, 'val emiInhibits = pacingEmi && Math.floorMod(beatNo, 4) == 2',
     'val emiInhibits = pacingEmi && Math.floorMod(beatNo, 4) == 2\n    val inappropriateInhibitionEvent = pacingInappropriateInhibition && Math.floorMod(beatNo, 3) == 1')
edit(wave, 'val pacingPulsePresent = when {\n        pacingEmi -> !emiInhibits',
     'val pacingPulsePresent = when {\n        pacingInappropriateInhibition -> !inappropriateInhibitionEvent\n        pacingEmi -> !emiInhibits')
edit(wave, '!(pacingEmi && emiInhibits) &&\n        !(pacingOversensing',
     '!(pacingEmi && emiInhibits) && !(pacingInappropriateInhibition && inappropriateInhibitionEvent) &&\n        !(pacingOversensing')
edit(wave, 'ventricularPacingAllowed && !(ventricularDemandOutput && ventricularIntrinsicSensed) && !insulationNoiseInhibits) ||',
     'ventricularPacingAllowed && !(ventricularDemandOutput && ventricularIntrinsicSensed) && !insulationNoiseInhibits && !emiInhibits && !inappropriateInhibitionEvent) ||')

picker = "app/src/test/java/com/example/ecgsimulator/PacingModesWaveformTest.kt"
edit(picker, '            "Стимуляция с синтезом (fusion)",\n', '')
# The test file's not-yet-modeled list now contains only Twiddler.
test = ROOT / "app/src/test/java/com/example/ecgsimulator/InappropriatePacingInhibitionTest.kt"
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertTrue
import org.junit.Test

class InappropriatePacingInhibitionTest {
    @Test
    fun falseSensingIntermittentlyInhibitsOutputWithoutMainsArtifact() {
        val label = "Стимуляция с inappropriate inhibition"
        val settings = EcgSettings(
            rhythm = EcgRhythmKeys.SINUS,
            pacingMode = "VVI",
            ventricularOutputAmplitude = 3.5f,
            scenarioPacing = label
        ).normalized()
        val intrinsic = settings.copy(scenarioPacing = "")
        assertTrue(scenarioOptionHasWaveformSupport(5, label))
        assertTrue(hasIndependentPacingSelection(settings))
        assertTrue(isPacingScenario(settings))
        assertTrue(activePacingMode(settings) == "VVI")
        val spikePhase = 0.53f - 0.018f
        for (lead in allLeads) {
            val delivered = ecgWave(spikePhase, settings, lead, false, false, 0) -
                ecgWave(spikePhase, intrinsic, lead, false, false, 0)
            val inhibited = ecgWave(spikePhase, settings, lead, false, false, 1) -
                ecgWave(spikePhase, intrinsic, lead, false, false, 1)
            assertTrue("A scheduled VVI pulse should be visible in $lead", delivered > 0.2f)
            assertTrue("False sensing should suppress the pulse in $lead", kotlin.math.abs(inhibited) < 0.08f)
            for (beat in 0..5) for (phase in listOf(0f, 0.18f, 0.34f, 0.50f, 0.53f, 0.72f, 0.96f)) {
                assertTrue("Non-finite inhibition waveform in $lead", ecgWave(phase, settings, lead, false, false, beat).isFinite())
            }
        }
    }
}
""")
gradle = "app/build.gradle.kts"
edit(gradle, "versionCode = 344", "versionCode = 345")
edit(gradle, 'versionName = "1.1.234"', 'versionName = "1.1.235"')
print("Applied inappropriate pacing inhibition for 1.1.235")
