from pathlib import Path
import os
root = Path(os.environ["PROJECT_ROOT"])
test = root / "app/src/test/java/com/example/ecgsimulator/EcgRenderedMorphologyTest.kt"
if test.exists():
    raise SystemExit("EcgRenderedMorphologyTest.kt already exists; refusing to overwrite")
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs

/** Render-level schematic morphology checks; not clinical diagnostic criteria. */
class EcgRenderedMorphologyTest {
    private fun sample(settings: EcgSettings, lead: String, offsetMs: Float, beatNo: Int = 0, vt: Boolean = false): Float {
        val rate = displayedHeartRate(settings.heartRate, settings.rhythm, settings.completeBlockVentricularRate).coerceAtLeast(1f)
        val rr = 60000f / rate
        val center = ventricularQrsPhase(settings, beatNo) ?: error("No ventricular activation")
        return ecgWave(center + offsetMs / rr, settings, lead, vt = vt, af = false, beatNo = beatNo)
    }

    private fun renderedFwhm(settings: EcgSettings, beatNo: Int = 0, vt: Boolean = false): Float {
        val rate = displayedHeartRate(settings.heartRate, settings.rhythm, settings.completeBlockVentricularRate).coerceAtLeast(1f)
        val rr = 60000f / rate
        val center = ventricularQrsPhase(settings, beatNo) ?: error("No ventricular activation")
        val values = (-120..120).map { offset -> offset.toFloat() to
            ecgWave(center + offset / rr, settings, "II", vt = vt, af = false, beatNo = beatNo) }
        val peakIndex = values.indices.filter { abs(values[it].first) <= 25f }.maxByOrNull { abs(values[it].second) }!!
        val threshold = abs(values[peakIndex].second) * 0.5f
        var left = peakIndex
        var right = peakIndex
        while (left > 0 && abs(values[left - 1].second) >= threshold) left--
        while (right < values.lastIndex && abs(values[right + 1].second) >= threshold) right++
        return values[right].first - values[left].first
    }

    @Test fun rbbbRPrimeIsRenderedInRightPrecordialLeads() {
        val block = EcgSettings(heartRate = 72f, qrs = 130f, finding = "БПНПГ")
        val control = block.copy(finding = "Без дополнительных изменений")
        val v1TerminalCue = sample(block, "V1", 60f) - sample(control, "V1", 60f)
        val v2TerminalCue = sample(block, "V2", 57f) - sample(control, "V2", 57f)
        assertTrue("Rendered V1 terminal R-prime contribution: $v1TerminalCue", v1TerminalCue > 0.12f)
        assertTrue("Rendered V2 terminal R-prime contribution: $v2TerminalCue", v2TerminalCue > 0.06f)
        assertTrue("V6 must not receive a right-precordial R-prime", bundleBranchComponents("БПНПГ", "V6").rPrimeAmplitude == 0f)
    }

    @Test fun lbbbHasRenderedLateralNotchAndPredominantlyNegativeV1() {
        val block = EcgSettings(heartRate = 72f, qrs = 140f, finding = "БЛНПГ")
        val control = block.copy(finding = "Без дополнительных изменений")
        val v6NotchCue = sample(block, "V6", 52f) - sample(control, "V6", 52f)
        assertTrue("Rendered V6 late notch contribution: $v6NotchCue", v6NotchCue > 0.05f)
        assertTrue("V1 predominantly negative", sample(block, "V1", 0f) < 0f)
        assertTrue("No lateral notch in V1", bundleBranchComponents("БЛНПГ", "V1").lateralNotchAmplitude == 0f)
    }

    @Test fun ventricularEctopyAndVtHaveBroaderRenderedQrsThanSinus() {
        val sinus = EcgSettings(heartRate = 120f, qrs = 90f)
        val vtWidth = renderedFwhm(sinus, vt = true)
        val sinusWidth = renderedFwhm(sinus)
        val pvc = sinus.copy(rhythm = EcgRhythmKeys.VENTRICULAR_PREMATURE_BEAT)
        val pvcWidth = renderedFwhm(pvc, beatNo = 3)
        assertTrue("Rendered VT QRS should be wider: sinus=$sinusWidth ms, VT=$vtWidth ms", vtWidth > sinusWidth + 5f)
        assertTrue("Rendered PVC QRS should be wider: sinus=$sinusWidth ms, PVC=$pvcWidth ms", pvcWidth > sinusWidth + 5f)
    }

    @Test fun rbbbTerminalSAndLbbbNotchStayLeadSpecific() {
        assertTrue(bundleBranchComponents("БПНПГ", "V6").terminalSAmplitude < 0f)
        assertTrue(bundleBranchComponents("БПНПГ", "V1").terminalSAmplitude == 0f)
        assertTrue(bundleBranchComponents("БЛНПГ", "V6").lateralNotchAmplitude > 0f)
        assertTrue(bundleBranchComponents("БЛНПГ", "V1").lateralNotchAmplitude == 0f)
    }
}
""", encoding="utf-8")
print("Replaced point-vs-peak assumptions with rendered waveform differential checks; added rendered VT/PVC width checks.")
