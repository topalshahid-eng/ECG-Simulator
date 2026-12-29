from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
engine = root / "app/src/main/java/com/example/ecgsimulator/EcgEngine.kt"
source = engine.read_text(encoding="utf-8")

replacements = {
    'gaussian(qrsCenter - 0.025f, qWidth, qAmplitude)': 'gaussian(qrsCenter - 25f / rrMs, qWidth, qAmplitude)',
    'gaussian(qrsCenter + 0.035f, if (lbbb || rbbb || vt || pvc) 0.035f * qrsMorphologyScale else qrsWidth, sAmp)': 'gaussian(qrsCenter + 35f / rrMs, if (lbbb || rbbb || vt || pvc) 0.035f * qrsMorphologyScale else qrsWidth, sAmp)',
    'gaussian(qrsCenter + 0.060f, 0.026f * qrsMorphologyScale, bundleComponents.rPrimeAmplitude)': 'gaussian(qrsCenter + 60f / rrMs, 0.026f * qrsMorphologyScale, bundleComponents.rPrimeAmplitude)',
    'gaussian(qrsCenter + 0.057f, 0.025f * qrsMorphologyScale, bundleComponents.rPrimeAmplitude)': 'gaussian(qrsCenter + 57f / rrMs, 0.025f * qrsMorphologyScale, bundleComponents.rPrimeAmplitude)',
    'gaussian(qrsCenter + 0.018f, 0.012f, 0.10f)': 'gaussian(qrsCenter + 18f / rrMs, 0.012f, 0.10f)',
    'gaussian(qrsCenter + 0.070f, 0.030f * qrsMorphologyScale, bundleComponents.terminalSAmplitude)': 'gaussian(qrsCenter + 70f / rrMs, 0.030f * qrsMorphologyScale, bundleComponents.terminalSAmplitude)',
    'gaussian(qrsCenter + 0.052f, 0.018f * qrsMorphologyScale, bundleComponents.lateralNotchAmplitude)': 'gaussian(qrsCenter + 52f / rrMs, 0.018f * qrsMorphologyScale, bundleComponents.lateralNotchAmplitude)',
    'val jTransitionStart = qrsCenter + 0.055f': 'val jTransitionStart = qrsCenter + 55f / rrMs',
}
for old, new in replacements.items():
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected exactly one occurrence for {old!r}, found {count}")
    source = source.replace(old, new)
engine.write_text(source, encoding="utf-8")

test = root / "app/src/test/java/com/example/ecgsimulator/EcgRenderedQrsTimingTest.kt"
if test.exists():
    raise SystemExit("EcgRenderedQrsTimingTest.kt already exists; refusing to overwrite")
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs

/**
 * Measures the actual generated lead-II trace in milliseconds.
 * These are display-engine regression checks, not clinical diagnostic criteria.
 */
class EcgRenderedQrsTimingTest {
    private data class Sample(val offsetMs: Float, val value: Float)

    private fun renderedQrsWidthMs(rate: Float, qrsMs: Float): Float {
        val settings = EcgSettings(heartRate = rate, qrs = qrsMs, pr = 160f, qt = 380f)
        val rrMs = 60000f / rate
        val center = ventricularQrsPhase(settings, beatNo = 0)
            ?: error("Expected a conducted sinus QRS at rate=$rate")
        val samples = (-360..360).map { index ->
            val offsetMs = index * 0.25f
            val phase = center + offsetMs / rrMs
            Sample(
                offsetMs,
                ecgWave(phase, settings, "II", vt = false, af = false, beatNo = 0)
            )
        }
        val peak = samples.filter { abs(it.offsetMs) <= 70f }
            .maxOf { abs(it.value) }
        val threshold = peak * 0.05f
        val active = samples.filter {
            abs(it.offsetMs) <= 90f && abs(it.value) >= threshold
        }
        assertTrue("QRS trace should cross the measurement threshold", active.size > 2)
        return active.last().offsetMs - active.first().offsetMs
    }

    @Test
    fun renderedQrsDurationDoesNotShrinkOrExpandWithHeartRate() {
        val rates = listOf(40f, 60f, 90f, 120f, 180f)
        val widths = rates.map { renderedQrsWidthMs(it, qrsMs = 100f) }
        val spread = widths.maxOrNull()!! - widths.minOrNull()!!
        assertTrue(
            "A 100 ms QRS must remain stable in real time across rates; " +
                "measured widths by rate=$rates were $widths (spread=$spread ms)",
            spread <= 15f
        )
    }

    @Test
    fun renderedQrsDurationRespondsToTheConfiguredQrsInterval() {
        val width80 = renderedQrsWidthMs(rate = 72f, qrsMs = 80f)
        val width140 = renderedQrsWidthMs(rate = 72f, qrsMs = 140f)
        assertTrue(
            "Increasing configured QRS from 80 to 140 ms must visibly broaden the trace; " +
                "measured 80 ms=$width80, 140 ms=$width140",
            width140 > width80 + 25f
        )
    }
}
""", encoding="utf-8")
print("Patched QRS/ST phase offsets to a millisecond timebase and added 2 rendered-trace timing tests.")
