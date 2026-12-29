from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
test = root / "app/src/test/java/com/example/ecgsimulator/EcgMedicalEngineInvariantTest.kt"
if test.exists():
    raise SystemExit("EcgMedicalEngineInvariantTest.kt already exists; refusing to overwrite")
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Cross-feature invariants for the educational ECG engine.
 * These tests protect physiologic relationships, not clinical diagnosis.
 */
class EcgMedicalEngineInvariantTest {
    @Test
    fun wenckebachProgressivelyLengthensPrThenDropsAndResets() {
        val beats = (0..7).map { wenckebachConduction(it, 150f) }
        assertTrue(beats[0].conducted)
        assertTrue(beats[1].conducted)
        assertTrue(beats[2].conducted)
        assertFalse(beats[3].conducted)
        assertTrue(beats[0].prMs < beats[1].prMs)
        assertTrue(beats[1].prMs < beats[2].prMs)
        assertEquals(beats[0].prMs, beats[4].prMs, 0.001f)
        assertEquals(3, beats[3].step)
        assertEquals(0, beats[4].step)
    }

    @Test
    fun mobitzIiKeepsPrConstantAcrossConductedAndBlockedBeats() {
        val beats = (0..7).map { mobitzIiConduction(it, 180f) }
        assertEquals(listOf(true, false, true, false, true, false, true, false), beats.map { it.conducted })
        assertTrue(beats.all { it.prMs == 180f })
    }

    @Test
    fun completeBlockAtrialPhaseIsIndependentAndWrapsWithinOneCycle() {
        val phases = (0..12).map { completeBlockAtrialPhase(it, 0.25f, 90f, 60f) }
        assertTrue(phases.all { it.isFinite() && it >= 0f && it < 1f })
        assertTrue(phases.distinct().size > 4)
        val atrialPhaseAtBeatOne = completeBlockAtrialPhase(1, 0.25f, 90f, 60f)
        val sameBeatDifferentVentricularRate = completeBlockAtrialPhase(1, 0.25f, 90f, 45f)
        assertTrue(kotlin.math.abs(atrialPhaseAtBeatOne - sameBeatDifferentVentricularRate) > 0.01f)
    }

    @Test
    fun ventricularActivationIsAbsentForNonOrganizedVentricularRhythms() {
        val absentRhythms = listOf(
            EcgRhythmKeys.ASYSTOLE,
            EcgRhythmKeys.ASYSTOLE_WITH_P_WAVES,
            EcgRhythmKeys.VENTRICULAR_FIBRILLATION,
            EcgRhythmKeys.VENTRICULAR_FLUTTER
        )
        absentRhythms.forEach { rhythm ->
            assertEquals("rhythm=$rhythm", null, ventricularQrsPhase(EcgSettings(rhythm = rhythm), 0))
        }
    }

    @Test
    fun bundleBranchComponentsAreLeadSpecificAndDoNotLeakAcrossPatterns() {
        val rbbbV1 = bundleBranchComponents("БПНПГ", "V1")
        val rbbbV2 = bundleBranchComponents("БПНПГ", "V2")
        val rbbbV6 = bundleBranchComponents("БПНПГ", "V6")
        assertTrue(rbbbV1.rPrimeAmplitude > rbbbV2.rPrimeAmplitude)
        assertEquals(0f, rbbbV6.rPrimeAmplitude, 0f)
        assertTrue(rbbbV6.terminalSAmplitude < 0f)

        val lbbbV6 = bundleBranchComponents("БЛНПГ", "V6")
        val lbbbV1 = bundleBranchComponents("БЛНПГ", "V1")
        assertTrue(lbbbV6.lateralNotchAmplitude > 0f)
        assertEquals(0f, lbbbV1.lateralNotchAmplitude, 0f)
        assertEquals(0f, lbbbV1.rPrimeAmplitude, 0f)
    }

    @Test
    fun qtcAndPWaveTimingRemainOrderedAcrossPhysiologicInputRange() {
        val rates = listOf(40f, 60f, 90f, 120f, 180f)
        val bazett = rates.map { qtcBazett(400f, it) }
        val fridericia = rates.map { qtcFridericia(400f, it) }
        assertTrue(bazett.zipWithNext().all { (a, b) -> b > a })
        assertTrue(fridericia.zipWithNext().all { (a, b) -> b > a })

        val pWidths = listOf(60f, 90f, 120f, 150f).map { pWaveSigmaPhase(it, 1000f) }
        assertTrue(pWidths.zipWithNext().all { (a, b) -> b > a })
    }

    @Test
    fun qrsActivationPhaseStaysFiniteAndInsideNormalizedCycle() {
        supportedRhythms.forEach { rhythm ->
            val settings = EcgSettings(rhythm = rhythm).normalized()
            for (beat in 0..7) {
                val phase = ventricularQrsPhase(settings, beat)
                if (phase != null) {
                    assertTrue("rhythm=$rhythm beat=$beat phase=$phase", phase.isFinite())
                    assertTrue("rhythm=$rhythm beat=$beat phase=$phase", phase in 0f..1f)
                }
            }
        }
    }
}
""", encoding="utf-8")
print("Added cross-feature medical-engine invariant matrix (7 tests)")
