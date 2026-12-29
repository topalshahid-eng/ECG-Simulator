from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
test = root / "app/src/test/java/com/example/ecgsimulator/EcgCalibrationLeadMatrixTest.kt"
test.parent.mkdir(parents=True, exist_ok=True)
content = r'''package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Calibration and voltage consistency across the standard 12-lead display.
 * These checks validate the simulator's internal mV-to-grid geometry only.
 */
class EcgCalibrationLeadMatrixTest {
    private val standardLeads = listOf(
        "I", "II", "III", "aVR", "aVL", "aVF",
        "V1", "V2", "V3", "V4", "V5", "V6"
    )
    private val gains = listOf(5f, 10f, 20f)

    private fun settings(gain: Float) = EcgSettings(
        gain = gain,
        axis = 25f,
        rhythm = EcgRhythmKeys.SINUS,
        finding = "Без дополнительных изменений"
    ).normalized()

    @Test
    fun calibrationPulseIsExactlyOneTwoOrFourLargeSquaresAtAllGridSizes() {
        for (smallStepPx in listOf(0.5f, 1f, 3f, 8f, 17f)) {
            val largeSquarePx = smallStepPx * 5f
            for (gain in gains) {
                val expectedLargeSquares = gain / 5f
                val actualLargeSquares =
                    calibrationPulseHeightPx(smallStepPx, gain) / largeSquarePx
                assertEquals(
                    "gain=" + gain + " smallStepPx=" + smallStepPx,
                    expectedLargeSquares,
                    actualLargeSquares,
                    0.0001f
                )
            }
        }
    }

    @Test
    fun standardTwelveLeadSignalsRemainInMillivoltsIndependentOfDisplayGain() {
        val phases = listOf(0.42f, 0.46f, 0.50f, 0.54f, 0.60f, 0.68f)
        for (lead in standardLeads) {
            for (phase in phases) {
                val reference = ecgWave(
                    phase, settings(5f), lead, vt = false, af = false, beatNo = 0
                )
                assertTrue("Reference must be finite: lead=" + lead + " phase=" + phase, reference.isFinite())
                for (gain in listOf(10f, 20f)) {
                    val actual = ecgWave(
                        phase, settings(gain), lead, vt = false, af = false, beatNo = 0
                    )
                    assertEquals("lead=" + lead + " phase=" + phase + " gain=" + gain, reference, actual, 0.000001f)
                }
            }
        }
    }

    @Test
    fun qrsVoltageMeasurementIsFiniteAndIndependentOfDisplayGainOnAllTwelveLeads() {
        for (lead in standardLeads) {
            val measurements = gains.map { gain ->
                measureQrsPeakToPeak(settings(gain), lead, false, false)
            }
            measurements.forEachIndexed { index, value ->
                assertNotNull("Missing QRS measurement: lead=" + lead + " gain=" + gains[index], value)
                assertTrue(
                    "QRS measurement must be finite and positive: lead=" + lead + " gain=" + gains[index] + " value=" + value,
                    value!!.isFinite() && value > 0f
                )
                assertEquals(
                    "QRS mV must not change with gain: lead=" + lead + " gain=" + gains[index],
                    measurements.first()!!,
                    value,
                    0.000001f
                )
            }
        }
    }

    @Test
    fun oneMillivoltWaveformAndCalibrationPulseShareTheSamePixelScale() {
        val smallSteps = listOf(0.5f, 2f, 8f, 14f)
        for (smallStepPx in smallSteps) {
            for (gain in gains) {
                val oneMvWaveformHeight = ecgMillimetersToPx(gain, smallStepPx)
                val calibrationHeight = calibrationPulseHeightPx(smallStepPx, gain)
                assertEquals(
                    "gain=" + gain + " smallStepPx=" + smallStepPx,
                    oneMvWaveformHeight,
                    calibrationHeight,
                    0.0001f
                )
                assertEquals(
                    "One mV must equal gain/5 large squares",
                    gain / 5f,
                    calibrationHeight / (smallStepPx * 5f),
                    0.0001f
                )
            }
        }
    }

    @Test
    fun standardLeadVoltagePatternDoesNotCollapseToOneIdenticalTrace() {
        val measurements = standardLeads.associateWith {
            measureQrsPeakToPeak(settings(10f), it, false, false)!!
        }
        assertTrue("All standard leads must have finite QRS voltage values",
            measurements.values.all { it.isFinite() })
        val spread = measurements.values.maxOrNull()!! - measurements.values.minOrNull()!!
        assertTrue("Lead-specific voltage projection must remain visible: " + measurements, spread > 0.02f)
    }
}
'''
if test.exists() and test.read_text() == content:
    print(f"Already present: {test}")
else:
    test.write_text(content)
    print(f"Wrote {test}")
