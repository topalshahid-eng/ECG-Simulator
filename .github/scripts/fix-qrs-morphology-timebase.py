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
        # Already-normalized source is acceptable on workflow retries.
        if count == 0 and new in source:
            continue
        raise SystemExit(f"Expected exactly one occurrence for {old!r}, found {count}")
    source = source.replace(old, new)
# Keep secondary QRS deflection widths in the same millisecond-based timebase.
# Their old fixed phase widths became shorter in milliseconds as heart rate rose.
helper = """
internal fun qrsMorphologyComponentWidth(qrsWidthPhase: Float, multiplier: Float): Float {
    val safeWidth = if (qrsWidthPhase.isFinite()) qrsWidthPhase.coerceIn(0.001f, 0.12f) else 0.012f
    val safeMultiplier = if (multiplier.isFinite()) multiplier.coerceIn(0.25f, 4f) else 1f
    return (safeWidth * safeMultiplier).coerceIn(0.001f, 0.30f)
}

"""
if "internal fun qrsMorphologyComponentWidth(" not in source:
    marker = "internal fun qrsPhaseWidth("
    if source.count(marker) != 1:
        raise SystemExit("Could not locate qrsPhaseWidth insertion point")
    source = source.replace(marker, helper + marker, 1)

width_replacements = {
    "if (lbbb || rbbb || vt || pvc) 0.035f * qrsMorphologyScale else qrsWidth":
        "if (lbbb || rbbb || vt || pvc) qrsMorphologyComponentWidth(qrsWidth, 2.9f) else qrsWidth",
    "0.026f * qrsMorphologyScale, bundleComponents.rPrimeAmplitude":
        "qrsMorphologyComponentWidth(qrsWidth, 2.17f), bundleComponents.rPrimeAmplitude",
    "0.025f * qrsMorphologyScale, bundleComponents.rPrimeAmplitude":
        "qrsMorphologyComponentWidth(qrsWidth, 2.08f), bundleComponents.rPrimeAmplitude",
    "0.030f * qrsMorphologyScale, bundleComponents.terminalSAmplitude":
        "qrsMorphologyComponentWidth(qrsWidth, 2.5f), bundleComponents.terminalSAmplitude",
    "0.018f * qrsMorphologyScale, bundleComponents.lateralNotchAmplitude":
        "qrsMorphologyComponentWidth(qrsWidth, 1.5f), bundleComponents.lateralNotchAmplitude",
}
for old, new in width_replacements.items():
    count = source.count(old)
    if count == 0 and new in source:
        continue
    if count != 1:
        raise SystemExit(f"Expected one QRS component width {old!r}; found {count}")
    source = source.replace(old, new, 1)

engine.write_text(source, encoding="utf-8")

test = root / "app/src/test/java/com/example/ecgsimulator/EcgRenderedQrsTimingTest.kt"
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs

/**
 * Measures the central R-wave lobe's FWHM in real milliseconds.
 * This isolates QRS depolarization from neighboring P/T/ST activity.
 * These are display-engine regression checks, not clinical diagnostic criteria.
 */
class EcgRenderedQrsTimingTest {
    private data class Sample(val offsetMs: Float, val value: Float)

    private fun renderedRWaveFwhmMs(rate: Float, qrsMs: Float): Float {
        val settings = EcgSettings(heartRate = rate, qrs = qrsMs, pr = 160f, qt = 380f)
        val rrMs = 60000f / rate
        val center = ventricularQrsPhase(settings, beatNo = 0)
            ?: error("Expected a conducted sinus QRS at rate=$rate")
        val samples = (-400..400).map { index ->
            val offsetMs = index * 0.25f
            val phase = center + offsetMs / rrMs
            Sample(offsetMs, ecgWave(phase, settings, "II", vt = false, af = false, beatNo = 0))
        }
        val peakIndex = samples.indices
            .filter { abs(samples[it].offsetMs) <= 20f }
            .maxByOrNull { abs(samples[it].value) }
            ?: error("No central R-wave samples")
        val threshold = abs(samples[peakIndex].value) * 0.5f
        assertTrue("Central R-wave peak must be measurable", threshold > 0.01f)
        var left = peakIndex
        var right = peakIndex
        while (left > 0 && abs(samples[left - 1].value) >= threshold &&
            abs(samples[left - 1].offsetMs) <= 60f) left--
        while (right < samples.lastIndex && abs(samples[right + 1].value) >= threshold &&
            abs(samples[right + 1].offsetMs) <= 60f) right++
        return samples[right].offsetMs - samples[left].offsetMs
    }

    @Test
    fun renderedRWaveWidthRemainsStableAcrossHeartRates() {
        val rates = listOf(40f, 60f, 90f, 120f, 180f)
        val widths = rates.map { renderedRWaveFwhmMs(it, qrsMs = 100f) }
        val spread = widths.maxOrNull()!! - widths.minOrNull()!!
        assertTrue(
            "Central R-wave FWHM must remain stable across rates; " +
                "rates=$rates, widths=$widths, spread=$spread ms",
            spread <= 3f
        )
    }

    @Test
    fun secondaryBundleBranchDeflectionWidthsRemainStableAcrossRates() {
        val rates = listOf(40f, 60f, 90f, 120f, 180f)
        val rrValues = rates.map { rate ->
            val rrMs = 60000f / rate
            val qrsWidth = qrsPhaseWidth(100f, rrMs, morphologyScale = 1.65f, userScale = 1f)
            qrsMorphologyComponentWidth(qrsWidth, 2.17f) * rrMs
        }
        val spreadMs = rrValues.maxOrNull()!! - rrValues.minOrNull()!!
        assertTrue(
            "Secondary QRS component width must remain stable in milliseconds; " +
                "rates=$rates, widthsMs=$rrValues, spread=$spreadMs",
            spreadMs <= 0.2f
        )
    }

    @Test
    fun renderedRWaveWidthRespondsToConfiguredQrsInterval() {
        val width80 = renderedRWaveFwhmMs(rate = 72f, qrsMs = 80f)
        val width140 = renderedRWaveFwhmMs(rate = 72f, qrsMs = 140f)
        assertTrue(
            "Increasing configured QRS must broaden the central R-wave; " +
                "80 ms=$width80, 140 ms=$width140",
            width140 > width80 + 8f
        )
    }
}
""", encoding="utf-8")
print("Normalized remaining fixed QRS morphology offsets and replaced the contaminated whole-window metric with central R-wave FWHM tests.")
