from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
test = root / "app/src/test/java/com/example/ecgsimulator/EcgLeadProjectionMatrixTest.kt"
if test.exists():
    raise SystemExit("EcgLeadProjectionMatrixTest.kt already exists; refusing to overwrite")
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Multi-lead and multi-rate consistency checks for the educational ECG display.
 * These verify geometric and timing relationships, not clinical diagnostic criteria.
 */
class EcgLeadProjectionMatrixTest {
    @Test
    fun limbLeadAxesHaveTheExpectedFrontalPlaneReferenceAngles() {
        val references = listOf(
            "I" to 0f,
            "II" to 60f,
            "III" to 120f,
            "aVR" to -150f,
            "aVL" to -30f,
            "aVF" to 90f
        )
        references.forEach { (lead, axis) ->
            assertEquals("lead=$lead axis=$axis", 1f, leadScale(lead, axis), 0.0001f)
        }
    }

    @Test
    fun frontalPlaneProjectionChangesPolarityConsistentlyWithAxis() {
        assertTrue("Lead I should be positive at a zero-degree axis", leadScale("I", 0f) > 0.99f)
        assertTrue("Lead I should reverse at a 180-degree axis", leadScale("I", 180f) < -0.99f)
        assertTrue("aVR should be negative for a +60-degree axis", leadScale("aVR", 60f) < 0f)
        assertTrue("aVL should retain a small positive near-isoelectric signal", leadScale("aVL", 60f) >= 0.25f)
        assertTrue("aVL should become negative as the axis moves inferior-right", leadScale("aVL", 120f) < 0f)
        assertTrue("aVF should be nearly isoelectric at a zero-degree axis", kotlin.math.abs(leadScale("aVF", 0f)) < 0.001f)
    }

    @Test
    fun precordialLeadScalingIsIndependentOfFrontalAxis() {
        val axes = listOf(-180f, -90f, 0f, 60f, 120f, 180f)
        for (lead in listOf("V1", "V2", "V3", "V4", "V5", "V6")) {
            val reference = leadScale(lead, axes.first())
            axes.drop(1).forEach { axis ->
                assertEquals("lead=$lead axis=$axis", reference, leadScale(lead, axis), 0f)
            }
        }
    }

    @Test
    fun normalAtrialAndRepolarizationLeadPolaritiesRemainCoherent() {
        assertTrue(pLeadScale("II") > 0f)
        assertTrue(pLeadScale("aVR") < 0f)
        assertTrue(tLeadScale("II") > 0f)
        assertTrue(tLeadScale("aVR") < 0f)
        assertTrue(tLeadScale("V1") < 0f)
        assertTrue(tLeadScale("V2") > 0f)
        assertTrue(tLeadScale("V3") < tLeadScale("V4"))
        assertTrue(tLeadScale("V4") < tLeadScale("V5"))
    }

    @Test
    fun qrsAndPWavePhaseWidthsPreserveMillisecondDurationAcrossRates() {
        val rates = listOf(40f, 60f, 90f, 120f, 180f)
        val qrsDurationProducts = rates.map { rate ->
            val rrMs = 60000f / rate
            qrsPhaseWidth(100f, rrMs, 1f, 1f) * rrMs
        }
        val pDurationProducts = rates.map { rate ->
            val rrMs = 60000f / rate
            pWaveSigmaPhase(90f, rrMs) * rrMs
        }
        qrsDurationProducts.forEach {
            assertEquals(qrsDurationProducts.first(), it, 0.01f)
        }
        pDurationProducts.forEach {
            assertEquals(pDurationProducts.first(), it, 0.01f)
        }
    }

    @Test
    fun normalAvlWaveformRemainsSmallAndPositiveAtItsNearIsoelectricAxis() {
        val settings = EcgSettings(axis = 60f, rhythm = "Синусовый ритм", finding = "Без дополнительных изменений")
        val qrsAtPeak = ecgWave(0.50f, settings, "aVL", vt = false, af = false, beatNo = 0)
        assertTrue("aVL should not become a dominant inverted complex in this normal-axis preset", qrsAtPeak > 0.05f)
        assertTrue("aVL should remain smaller than lead II", qrsAtPeak < ecgWave(0.50f, settings, "II", vt = false, af = false, beatNo = 0))
    }
}
""", encoding="utf-8")
print("Added six-lead projection and multi-rate timing matrix (6 tests)")
