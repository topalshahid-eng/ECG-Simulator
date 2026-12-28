from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
test_dir = root / "app/src/test/java/com/example/ecgsimulator"
test_dir.mkdir(parents=True, exist_ok=True)
target = test_dir / "EcgLeadTerritoryConsistencyTest.kt"

content = r"""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Regression checks for cross-lead coherence of the simulator's educational
 * ST/T territory patterns. These are schematic display invariants, not
 * diagnostic criteria or a substitute for clinical ECG interpretation.
 */
class EcgLeadTerritoryConsistencyTest {
    private val baseline = EcgSettings(
        rhythm = EcgRhythmKeys.SINUS,
        finding = "Без дополнительных изменений"
    ).normalized()

    private fun stDelta(finding: String, lead: String): Float {
        val altered = baseline.copy(finding = finding).normalized()
        // At 72 bpm and default intervals, phase 0.60 lies on the ST plateau.
        return ecgWave(0.60f, altered, lead, vt = false, af = false, beatNo = 0) -
            ecgWave(0.60f, baseline, lead, vt = false, af = false, beatNo = 0)
    }

    private fun assertDelta(finding: String, lead: String, expected: Float) {
        assertEquals("$finding in $lead", expected, stDelta(finding, lead), 0.015f)
    }

    @Test
    fun anteriorStElevationIsConfinedToAnteriorLeadsWithInferiorReciprocity() {
        for (lead in listOf("V1", "V2", "V3", "V4")) assertDelta("ИМпST передний", lead, 0.34f)
        for (lead in listOf("II", "III", "aVF")) assertDelta("ИМпST передний", lead, -0.13f)
        for (lead in listOf("I", "aVL", "V5", "V6")) assertDelta("ИМпST передний", lead, 0f)
    }

    @Test
    fun inferiorStElevationHasExpectedReciprocalLateralChanges() {
        for (lead in listOf("II", "III", "aVF")) assertDelta("ИМпST нижний", lead, 0.34f)
        for (lead in listOf("I", "aVL", "V5", "V6")) assertDelta("ИМпST нижний", lead, -0.12f)
    }

    @Test
    fun lateralStElevationHasInferiorReciprocity() {
        for (lead in listOf("I", "aVL", "V5", "V6")) assertDelta("ИМпST боковой", lead, 0.32f)
        for (lead in listOf("II", "III", "aVF")) assertDelta("ИМпST боковой", lead, -0.10f)
    }

    @Test
    fun posteriorPatternPairsPosteriorElevationWithAnteriorDepression() {
        for (lead in listOf("V7", "V8", "V9")) assertDelta("ИМпST задний", lead, 0.32f)
        for (lead in listOf("V1", "V2", "V3")) assertDelta("ИМпST задний", lead, -0.20f)
    }

    @Test
    fun rightVentricularPatternIncludesRightSidedAndInferiorLeads() {
        for (lead in listOf("V3R", "V4R", "V5R", "V6R")) assertDelta("ИМпST правого желудочка", lead, 0.30f)
        for (lead in listOf("II", "III", "aVF")) assertDelta("ИМпST правого желудочка", lead, 0.22f)
        for (lead in listOf("I", "aVL")) assertDelta("ИМпST правого желудочка", lead, -0.12f)
    }

    @Test
    fun diffuseStDepressionPreservesReciprocalAvrElevation() {
        assertDelta("Депрессия ST диффузная", "aVR", 0.16f)
        for (lead in standardLeads.filter { it != "aVR" }) {
            assertDelta("Депрессия ST диффузная", lead, -0.17f)
        }
    }

    @Test
    fun anteriorTInversionDoesNotInvertInferiorOrLateralTerritories() {
        val altered = baseline.copy(finding = "Инверсия T передняя").normalized()
        val anteriorDelta = ecgWave(0.72f, altered, "V3", false, false, 0) -
            ecgWave(0.72f, baseline, "V3", false, false, 0)
        val inferiorDelta = ecgWave(0.72f, altered, "II", false, false, 0) -
            ecgWave(0.72f, baseline, "II", false, false, 0)
        val lateralDelta = ecgWave(0.72f, altered, "V5", false, false, 0) -
            ecgWave(0.72f, baseline, "V5", false, false, 0)

        assertTrue("Anterior T wave should invert", anteriorDelta < -0.35f)
        assertEquals("Inferior T wave should remain unchanged", 0f, inferiorDelta, 0.015f)
        assertEquals("Lateral T wave should remain unchanged", 0f, lateralDelta, 0.015f)
    }
}
"""

if target.exists() and target.read_text(encoding="utf-8") == content:
    print("Lead-territory regression suite already present.")
else:
    target.write_text(content, encoding="utf-8")
    print("Added seven cross-lead territory consistency tests.")
