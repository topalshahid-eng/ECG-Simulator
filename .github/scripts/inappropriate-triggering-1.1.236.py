from pathlib import Path
ROOT = Path("source-project")
def rep(rel, old, new, count=1):
    p = ROOT / rel
    s = p.read_text()
    n = s.count(old)
    if n != count:
        raise SystemExit(f"{rel}: expected {count} matches, found {n}: {old[:120]!r}")
    p.write_text(s.replace(old, new))

models = "app/src/main/java/com/example/ecgsimulator/EcgModels.kt"
rep(models,
    '"Электромагнитные помехи (EMI)", "Стимуляция с inappropriate inhibition")) return false',
    '"Электромагнитные помехи (EMI)", "Стимуляция с inappropriate inhibition", "Стимуляция с inappropriate triggering")) return false')
rep(models,
    'settings.isElectromagneticInterferenceScenario() || settings.scenarioPacing == "Стимуляция с inappropriate inhibition" -> "VVI"',
    'settings.isElectromagneticInterferenceScenario() || settings.scenarioPacing in setOf("Стимуляция с inappropriate inhibition", "Стимуляция с inappropriate triggering") -> "VVI"')

adapters = "app/src/main/java/com/example/ecgsimulator/EcgScenarioEngineAdapters.kt"
rep(adapters,
    '"Стимуляция с интерференцией (oversensing)", "Стимуляция с inappropriate inhibition", "Стимуляция с pacemaker-mediated tachycardia (PMT)"',
    '"Стимуляция с интерференцией (oversensing)", "Стимуляция с inappropriate inhibition", "Стимуляция с inappropriate triggering", "Стимуляция с pacemaker-mediated tachycardia (PMT)"')

wave = "app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt"
rep(wave,
    'val pacingInappropriateInhibition = independentPacing && s.scenarioPacing == "Стимуляция с inappropriate inhibition"',
    'val pacingInappropriateInhibition = independentPacing && s.scenarioPacing == "Стимуляция с inappropriate inhibition"\n    // False sensing spuriously triggers a ventricular output on one cycle in three.\n    val pacingInappropriateTriggering = independentPacing && s.scenarioPacing == "Стимуляция с inappropriate triggering"')
rep(wave,
    'pacingLeadFracture || pacingInappropriateInhibition',
    'pacingLeadFracture || pacingInappropriateInhibition || pacingInappropriateTriggering')
rep(wave,
    'val inappropriateInhibitionEvent = pacingInappropriateInhibition && Math.floorMod(beatNo, 3) == 1',
    'val inappropriateInhibitionEvent = pacingInappropriateInhibition && Math.floorMod(beatNo, 3) == 1\n    val inappropriateTriggeringEvent = pacingInappropriateTriggering && Math.floorMod(beatNo, 3) == 1')
rep(wave,
    'pacingInappropriateInhibition -> !inappropriateInhibitionEvent\n        pacingEmi',
    'pacingInappropriateInhibition -> !inappropriateInhibitionEvent\n        pacingInappropriateTriggering -> inappropriateTriggeringEvent\n        pacingEmi')
rep(wave,
    '(!pacingUndersensing || undersensingEvent) && ventricularOutputAdequate',
    '(!pacingUndersensing || undersensingEvent) && (!pacingInappropriateTriggering || inappropriateTriggeringEvent) && ventricularOutputAdequate')
rep(wave,
    'pacingUndersensing -> qrsCenter + 0.065f // inappropriate pulse after an undersensed intrinsic complex\n        else',
    'pacingUndersensing || pacingInappropriateTriggering -> qrsCenter + 0.065f // inappropriate pulse after an intrinsic complex\n        else')
rep(wave,
    'val pacedMorphCenter = if (pacingUndersensing) qrsCenter + 0.083f else qrsCenter',
    'val pacedMorphCenter = if (pacingUndersensing || pacingInappropriateTriggering) qrsCenter + 0.083f else qrsCenter')

test = ROOT / "app/src/test/java/com/example/ecgsimulator/InappropriatePacingTriggeringTest.kt"
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertTrue
import org.junit.Test

class InappropriatePacingTriggeringTest {
    @Test
    fun falseSensingIntermittentlyTriggersAnExtraVentricularOutput() {
        val label = "Стимуляция с inappropriate triggering"
        val settings = EcgSettings(
            rhythm = EcgRhythmKeys.SINUS,
            pacingMode = "VVI",
            ventricularOutputAmplitude = 3.5f,
            scenarioPacing = label
        ).normalized()
        val intrinsic = settings.copy(scenarioPacing = "")
        assertTrue(scenarioOptionHasWaveformSupport(5, label))
        assertTrue(hasIndependentPacingSelection(settings))
        assertTrue(activePacingMode(settings) == "VVI")
        val spikePhase = 0.50f + 0.065f
        for (lead in allLeads) {
            val triggered = ecgWave(spikePhase, settings, lead, false, false, 1) -
                ecgWave(spikePhase, intrinsic, lead, false, false, 1)
            val quiet = ecgWave(spikePhase, settings, lead, false, false, 0) -
                ecgWave(spikePhase, intrinsic, lead, false, false, 0)
            assertTrue("False sensing should trigger an extra pacing spike in $lead", triggered > 0.2f)
            assertTrue("Triggered cycle must differ from a non-trigger cycle in $lead", kotlin.math.abs(ecgWave(spikePhase, settings, lead, false, false, 1) - ecgWave(spikePhase, settings, lead, false, false, 0)) > 0.2f)
            for (beat in 0..5) for (phase in listOf(0f, 0.18f, 0.34f, 0.50f, 0.53f, 0.60f, 0.72f, 0.96f)) {
                assertTrue("Non-finite triggering waveform in $lead", ecgWave(phase, settings, lead, false, false, beat).isFinite())
            }
        }
    }
}
""")
gradle = "app/build.gradle.kts"
rep(gradle, "versionCode = 345", "versionCode = 346")
rep(gradle, 'versionName = "1.1.235"', 'versionName = "1.1.236"')
print("Applied 1.1.236 inappropriate-triggering model and regression test")

# Re-run 1.1.236 CI against the corrected regression assertion.
