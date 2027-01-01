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
    '"Стимуляция с inappropriate inhibition", "Стимуляция с inappropriate triggering")) return false',
    '"Стимуляция с inappropriate inhibition", "Стимуляция с inappropriate triggering", "Стимуляция с синтезом (fusion)")) return false')
rep(models,
    '"Стимуляция с inappropriate inhibition", "Стимуляция с inappropriate triggering") -> "VVI"',
    '"Стимуляция с inappropriate inhibition", "Стимуляция с inappropriate triggering", "Стимуляция с синтезом (fusion)") -> "VVI"')

adapters = "app/src/main/java/com/example/ecgsimulator/EcgScenarioEngineAdapters.kt"
rep(adapters,
    '"Стимуляция с inappropriate triggering", "Стимуляция с pacemaker-mediated tachycardia (PMT)"',
    '"Стимуляция с inappropriate triggering", "Стимуляция с синтезом (fusion)", "Стимуляция с pacemaker-mediated tachycardia (PMT)"')

wave = "app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt"
rep(wave,
    'val ventricularPaced = !pacingPseudofusion && (s.rhythm == EcgRhythmKeys.VENTRICULAR_PACING',
    'val ventricularPaced = !pacingPseudofusion && !pacingFusion && (s.rhythm == EcgRhythmKeys.VENTRICULAR_PACING')

rep(wave,
    '&& (!(ventricularDemandOutput && ventricularIntrinsicSensed) || pacingPseudofusion) && pacingPulsePresent',
    '&& (!(ventricularDemandOutput && ventricularIntrinsicSensed) || pacingPseudofusion || (pacingFusion && pacingFusionEvent)) && pacingPulsePresent')
timing = "app/src/main/java/com/example/ecgsimulator/EcgRhythmTiming.kt"
rep(timing,
    'val pseudofusion = independent && settings.scenarioPacing == "Стимуляция с псевдофузией"',
    'val pseudofusion = independent && settings.scenarioPacing == "Стимуляция с псевдофузией"\n    val fusion = independent && settings.scenarioPacing == "Стимуляция с синтезом (fusion)"')
rep(timing,
    'val ventricularPaced = !pseudofusion && (settings.rhythm == EcgRhythmKeys.VENTRICULAR_PACING',
    'val ventricularPaced = !pseudofusion && !fusion && (settings.rhythm == EcgRhythmKeys.VENTRICULAR_PACING')
rep(wave,
    'if (((pacingPseudofusion || ventricularPaced || dualPaced || asynchronousVentricular) && ventricularPacingAllowed',
    'if ((((pacingFusion && pacingFusionEvent) || pacingPseudofusion || ventricularPaced || dualPaced || asynchronousVentricular) && ventricularPacingAllowed')
rep(wave,
    'val ventricularPacingWasRequired = !pacingPseudofusion && (((ventricularPaced || dualPaced || asynchronousVentricular)',
    'val ventricularPacingWasRequired = !pacingPseudofusion && ((pacingFusion && pacingFusionEvent) || ((ventricularPaced || dualPaced || asynchronousVentricular)')

rep(wave,
    'val pacingInappropriateTriggering = independentPacing && s.scenarioPacing == "Стимуляция с inappropriate triggering"',
    'val pacingInappropriateTriggering = independentPacing && s.scenarioPacing == "Стимуляция с inappropriate triggering"\n    // Fusion occurs when an intrinsic ventricular activation coincides with a scheduled pacing output.\n    val pacingFusion = independentPacing && s.scenarioPacing == "Стимуляция с синтезом (fusion)"')
rep(wave,
    'val inappropriateTriggeringEvent = pacingInappropriateTriggering && Math.floorMod(beatNo, 3) == 1',
    'val inappropriateTriggeringEvent = pacingInappropriateTriggering && Math.floorMod(beatNo, 3) == 1\n    // Deterministic intermittent fusion beat for reproducible teaching and tests.\n    val pacingFusionEvent = pacingFusion && Math.floorMod(beatNo, 3) == 1')
rep(wave,
    'pacingInappropriateTriggering -> inappropriateTriggeringEvent\n        pacingEmi ->',
    'pacingInappropriateTriggering -> inappropriateTriggeringEvent\n        pacingFusion -> pacingFusionEvent\n        pacingEmi ->')
rep(wave,
    '(!pacingInappropriateTriggering || inappropriateTriggeringEvent) && ventricularOutputAdequate',
    '(!pacingInappropriateTriggering || inappropriateTriggeringEvent) && (!pacingFusion || pacingFusionEvent) && ventricularOutputAdequate')
rep(wave,
    'val qrs = ((primaryQrs * (1f - fusionWeight)) + (fusionEscapeQrs * fusionWeight) + tachyBradySecondQrs) * blockEffect * sinusQrsContribution',
    'val qrs = ((primaryQrs * (if (pacingFusionEvent) 0.58f else 1f) * (1f - fusionWeight)) + (fusionEscapeQrs * fusionWeight) + tachyBradySecondQrs) * blockEffect * sinusQrsContribution')
rep(wave,
    '    } else 0f\n    val t = tWave * blockEffect',
    '    } else 0f\n    val pacedQrsMorphologyAdjusted = pacedQrsMorphology * if (pacingFusionEvent) 0.42f else 1f\n    val t = tWave * blockEffect')
rep(wave,
    'qrs + atrialParasystoleQrs + ventricularParasystoleQrs + pacedQrsMorphology + stShape',
    'qrs + atrialParasystoleQrs + ventricularParasystoleQrs + pacedQrsMorphologyAdjusted + stShape')

test = ROOT / "app/src/test/java/com/example/ecgsimulator/PacingFusionTest.kt"
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertTrue
import org.junit.Test

class PacingFusionTest {
    @Test
    fun intrinsicAndPacedActivationProduceIntermittentHybridQrs() {
        val label = "Стимуляция с синтезом (fusion)"
        val settings = EcgSettings(
            rhythm = EcgRhythmKeys.SINUS,
            pacingMode = "VVI",
            ventricularOutputAmplitude = 3.5f,
            scenarioPacing = label
        ).normalized()
        val intrinsic = settings.copy(scenarioPacing = "")
        assertTrue("Fusion option must be enabled only with its waveform model", scenarioOptionHasWaveformSupport(5, label))
        assertTrue(hasIndependentPacingSelection(settings))
        assertTrue(isPacingScenario(settings))
        assertTrue(activePacingMode(settings) == "VVI")

        for (lead in allLeads) {
            val qrsPhase = ventricularQrsPhase(settings, 1) ?: 0.50f
            val spikePhase = qrsPhase - 0.018f
            val fused = ecgWave(spikePhase, settings, lead, false, false, 1)
            val ordinary = ecgWave(spikePhase, intrinsic, lead, false, false, 1)
            assertTrue("Fusion pacing spike missing in $lead", fused - ordinary > 0.2f)

            // Compare the non-event beat at its own QRS-relative phase.
            val quietPhase = 0.50f
            val quietDelta = ecgWave(quietPhase, settings, lead, false, false, 0) -
                ecgWave(quietPhase, intrinsic, lead, false, false, 0)
            assertTrue("Fusion output must be absent on non-event beat in $lead (delta=$quietDelta)", kotlin.math.abs(quietDelta) < 0.05f)
            for (beat in 0..8) {
                for (phase in listOf(0f, 0.18f, 0.34f, 0.48f, 0.50f, 0.53f, 0.60f, 0.72f, 0.96f)) {
                    val value = ecgWave(phase, settings, lead, false, false, beat)
                    assertTrue("Non-finite fusion waveform in $lead beat=$beat", value.isFinite())
                }
            }
        }
    }
}
""")

gradle = "app/build.gradle.kts"
rep(gradle, "versionCode = 346", "versionCode = 347")
rep(gradle, 'versionName = "1.1.236"', 'versionName = "1.1.237"')
print("Applied 1.1.237 intermittent pacing-fusion model and regression test")
