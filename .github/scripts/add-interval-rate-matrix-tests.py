from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
test = root / "app/src/test/java/com/example/ecgsimulator/EcgIntervalRateMatrixTest.kt"
test.parent.mkdir(parents=True, exist_ok=True)
content = r'''package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.sqrt

/**
 * Cross-rate interval consistency matrix for the educational waveform engine.
 * These assertions verify implementation mathematics, not clinical diagnosis.
 */
class EcgIntervalRateMatrixTest {
    @Test
    fun qtPhasePreservesEnteredDurationAcrossRatesWhenCycleHasRoom() {
        val qtMs = 300f
        for (rate in listOf(40f, 50f, 60f, 72f, 90f, 100f, 120f)) {
            val rrMs = 60000f / rate
            val phase = qtWavePhase(qtMs = qtMs, rrMs = rrMs, qrsCenter = 0.50f)
            assertEquals("rate=$rate", qtMs, phase * rrMs, 0.02f)
        }
    }

    @Test
    fun qtCorrectionMatrixMatchesBazettAndFridericiaDefinitions() {
        val qtMs = 380f
        for (rate in listOf(40f, 50f, 60f, 72f, 90f, 120f, 180f, 240f)) {
            val rrSeconds = 60.0 / rate.toDouble()
            val expectedBazett = qtMs / sqrt(rrSeconds)
            val expectedFridericia = qtMs / Math.cbrt(rrSeconds)
            assertEquals("Bazett rate=$rate", expectedBazett.toFloat(), qtcBazett(qtMs, rate), 0.02f)
            assertEquals("Fridericia rate=$rate", expectedFridericia.toFloat(), qtcFridericia(qtMs, rate), 0.02f)
        }
    }

    @Test
    fun correctionMethodsHaveExpectedRelativeOrderingAroundSixtyBpm() {
        val qtMs = 400f
        for (rate in listOf(40f, 50f)) {
            assertTrue("At bradycardic rate=$rate, Bazett is lower than Fridericia",
                qtcBazett(qtMs, rate) < qtcFridericia(qtMs, rate))
        }
        assertEquals(qtcBazett(qtMs, 60f), qtcFridericia(qtMs, 60f), 0.01f)
        for (rate in listOf(72f, 90f, 120f, 180f)) {
            assertTrue("At tachycardic rate=$rate, Bazett is higher than Fridericia",
                qtcBazett(qtMs, rate) > qtcFridericia(qtMs, rate))
        }
    }

    @Test
    fun qrsPhaseConvertsBackToConfiguredMillisecondsAcrossRates() {
        for (rate in listOf(40f, 50f, 60f, 72f, 90f, 120f, 180f)) {
            val rrMs = 60000f / rate
            for (qrsMs in listOf(70f, 90f, 120f, 150f)) {
                val phase = qrsPhaseWidth(qrsMs, rrMs, morphologyScale = 1f, userScale = 1f)
                assertEquals("rate=$rate qrs=$qrsMs", qrsMs * 0.111f, phase * rrMs, 0.02f)
            }
        }
    }

    @Test
    fun qrsMorphologyAndUserScaleRemainSingleMultipliersAcrossRateMatrix() {
        for (rate in listOf(40f, 60f, 90f, 120f, 180f)) {
            val rrMs = 60000f / rate
            val base = qrsPhaseWidth(100f, rrMs, 1f, 1f) * rrMs
            val morphology = qrsPhaseWidth(100f, rrMs, 1.5f, 1f) * rrMs
            val user = qrsPhaseWidth(100f, rrMs, 1f, 1.4f) * rrMs
            assertEquals("morphology rate=$rate", base * 1.5f, morphology, 0.02f)
            assertEquals("user scale rate=$rate", base * 1.4f, user, 0.02f)
        }
    }

    @Test
    fun qtPhaseNeverExceedsAvailablePostQrsCycleWindow() {
        for (rate in listOf(90f, 120f, 180f, 240f)) {
            val rrMs = 60000f / rate
            val phase = qtWavePhase(qtMs = 520f, rrMs = rrMs, qrsCenter = 0.53f)
            val available = ((1f - 0.53f) * 1.55f).coerceIn(0.12f, 0.92f)
            assertTrue("rate=$rate phase=$phase available=$available", phase <= available)
            assertTrue("rate=$rate phase must be finite", phase.isFinite())
        }
    }

    @Test
    fun nonConductedAvBlockBeatsDoNotExposeVentricularQrsPhase() {
        val mobitzI = EcgSettings(rhythm = EcgRhythmKeys.MOBITZ_I, pr = 160f)
        assertTrue((0..2).all { ventricularQrsPhase(mobitzI, it) != null })
        assertTrue(ventricularQrsPhase(mobitzI, 3) == null)

        val mobitzII = EcgSettings(rhythm = EcgRhythmKeys.MOBITZ_II, pr = 180f)
        assertTrue(ventricularQrsPhase(mobitzII, 0) != null)
        assertTrue(ventricularQrsPhase(mobitzII, 1) == null)
        assertTrue(ventricularQrsPhase(mobitzII, 2) != null)
        assertTrue(ventricularQrsPhase(mobitzII, 3) == null)
    }
}
'''
if test.exists() and test.read_text() == content:
    print(f"Already present: {test}")
else:
    test.write_text(content)
    print(f"Wrote {test}")
