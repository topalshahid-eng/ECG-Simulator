from pathlib import Path
import os
root = Path(os.environ["PROJECT_ROOT"])
test = root / "app/src/test/java/com/example/ecgsimulator/EcgRenderedMorphologyTest.kt"
if test.exists():
    raise SystemExit("EcgRenderedMorphologyTest.kt already exists; refusing to overwrite")
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertTrue
import org.junit.Test

/** Render-level schematic morphology checks; not clinical diagnostic criteria. */
class EcgRenderedMorphologyTest {
    private fun sample(settings: EcgSettings, lead: String, offsetMs: Float): Float {
        val rate = displayedHeartRate(settings.heartRate, settings.rhythm, settings.completeBlockVentricularRate).coerceAtLeast(1f)
        val rr = 60000f / rate
        val center = ventricularQrsPhase(settings, 0) ?: error("No ventricular activation")
        return ecgWave(center + offsetMs / rr, settings, lead, vt = false, af = false, beatNo = 0)
    }

    @Test fun rbbbRPrimeIsRenderedInRightPrecordialLeads() {
        val s = EcgSettings(heartRate = 72f, qrs = 130f, finding = "БПНПГ")
        assertTrue("V1 terminal R-prime", sample(s, "V1", 60f) > sample(s, "V1", 0f) + 0.12f)
        assertTrue("V2 terminal positive deflection", sample(s, "V2", 60f) > sample(s, "V2", 0f) + 0.06f)
        assertTrue("V6 must not show V1-type R-prime", bundleBranchComponents("БПНПГ", "V6").rPrimeAmplitude == 0f)
    }

    @Test fun lbbbHasLateLateralNotchAndPredominantlyNegativeV1() {
        val s = EcgSettings(heartRate = 72f, qrs = 140f, finding = "БЛНПГ")
        assertTrue("V6 lateral notch", sample(s, "V6", 52f) > sample(s, "V6", 0f) + 0.04f)
        assertTrue("V1 predominantly negative", sample(s, "V1", 0f) < 0f)
        assertTrue("No lateral notch in V1", bundleBranchComponents("БЛНПГ", "V1").lateralNotchAmplitude == 0f)
    }

    @Test fun ventricularEctopyAndVtUseBroadQrsEnvelope() {
        val rr = 60000f / 120f
        val narrowMs = qrsPhaseWidth(90f, rr, 1f, 1f) * rr
        val broadMs = qrsPhaseWidth(90f, rr, 1.65f, 1f) * rr
        assertTrue("Broad ventricular activation must exceed narrow QRS", broadMs > narrowMs * 1.5f)
    }

    @Test fun rbbbTerminalSAndLbbbNotchStayLeadSpecific() {
        assertTrue(bundleBranchComponents("БПНПГ", "V6").terminalSAmplitude < 0f)
        assertTrue(bundleBranchComponents("БПНПГ", "V1").terminalSAmplitude == 0f)
        assertTrue(bundleBranchComponents("БЛНПГ", "V6").lateralNotchAmplitude > 0f)
        assertTrue(bundleBranchComponents("БЛНПГ", "V1").lateralNotchAmplitude == 0f)
    }
}
""", encoding="utf-8")
print("Added four rendered QRS morphology regression tests")
