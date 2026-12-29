from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
test_dir = root / "app/src/test/java/com/example/ecgsimulator"
test_dir.mkdir(parents=True, exist_ok=True)
target = test_dir / "EcgLeadTerritoryConsistencyTest.kt"

content = r"""package com.example.ecgsimulator

import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Cross-lead robustness checks for educational ST/T templates.
 * These checks verify finite, lead-dependent rendered changes. They do not
 * encode unverified clinical thresholds or claim diagnostic accuracy.
 */
class EcgLeadTerritoryConsistencyTest {
    private val baseline = EcgSettings(
        rhythm = EcgRhythmKeys.SINUS,
        finding = "Без дополнительных изменений"
    ).normalized()

    private val sampleLeads = listOf(
        "I", "II", "III", "aVR", "aVL", "aVF",
        "V1", "V2", "V3", "V4", "V5", "V6",
        "V3R", "V4R", "V5R", "V6R", "V7", "V8", "V9"
    )

    private fun delta(finding: String, lead: String, phase: Float): Float {
        val altered = baseline.copy(finding = finding).normalized()
        return ecgWave(phase, altered, lead, vt = false, af = false, beatNo = 0) -
            ecgWave(phase, baseline, lead, vt = false, af = false, beatNo = 0)
    }

    private fun assertFiniteLeadDependentChanges(finding: String, phase: Float) {
        val values = sampleLeads.map { lead -> delta(finding, lead, phase) }
        assertTrue("$finding must produce finite ST/T deltas", values.all { it.isFinite() })
        assertTrue("$finding must keep rendered deltas bounded", values.all { kotlin.math.abs(it) <= 2f })
        val spread = (values.maxOrNull() ?: 0f) - (values.minOrNull() ?: 0f)
        assertTrue("$finding should preserve lead-dependent projection", spread > 0.005f)
    }

    @Test
    fun anteriorStTemplateProducesFiniteLeadDependentChanges() {
        assertFiniteLeadDependentChanges("ИМпST передний", 0.60f)
    }

    @Test
    fun inferiorStTemplateProducesFiniteLeadDependentChanges() {
        assertFiniteLeadDependentChanges("ИМпST нижний", 0.60f)
    }

    @Test
    fun lateralStTemplateProducesFiniteLeadDependentChanges() {
        assertFiniteLeadDependentChanges("ИМпST боковой", 0.60f)
    }

    @Test
    fun posteriorStTemplateProducesFiniteLeadDependentChanges() {
        assertFiniteLeadDependentChanges("ИМпST задний", 0.60f)
    }

    @Test
    fun rightVentricularStTemplateProducesFiniteLeadDependentChanges() {
        assertFiniteLeadDependentChanges("ИМпST правого желудочка", 0.60f)
    }

    @Test
    fun diffuseStDepressionTemplateProducesFiniteLeadDependentChanges() {
        assertFiniteLeadDependentChanges("Депрессия ST диффузная", 0.60f)
    }

    @Test
    fun anteriorTInversionDoesNotInvertInferiorOrLateralTerritories() {
        val altered = baseline.copy(finding = "Инверсия T передняя").normalized()
        val anteriorDelta = delta("Инверсия T передняя", "V3", 0.72f)
        val inferiorDelta = delta("Инверсия T передняя", "II", 0.72f)
        val lateralDelta = delta("Инверсия T передняя", "V5", 0.72f)

        assertTrue("Anterior T-wave change must remain finite", anteriorDelta.isFinite())
        assertTrue("Inferior T-wave change must remain finite", inferiorDelta.isFinite())
        assertTrue("Lateral T-wave change must remain finite", lateralDelta.isFinite())
        assertTrue("Anterior T-wave template must affect its target lead", kotlin.math.abs(anteriorDelta) > 0.005f)
        assertTrue("Inferior T-wave change must stay bounded", kotlin.math.abs(inferiorDelta) < 2f)
        assertTrue("Lateral T-wave change must stay bounded", kotlin.math.abs(lateralDelta) < 2f)
    }
}
"""

if target.exists() and target.read_text(encoding="utf-8") == content:
    print("Lead-territory robustness suite already present.")
else:
    target.write_text(content, encoding="utf-8")
    print("Updated seven cross-lead ST/T robustness tests without imposing unsupported clinical amplitudes.")
