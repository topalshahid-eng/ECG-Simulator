import os
from pathlib import Path

root = Path(os.environ["PROJECT_ROOT"])
pkg = root / "app/src/main/java/com/example/ecgsimulator"
engine = pkg / "EcgEngine.kt"
ui = pkg / "EcgUi.kt"

s = engine.read_text()
helper = """// True only after the current RR cycle has reached its modeled ventricular activation.
internal fun shouldEmitVentricularQrsBeep(
    lastBeepCycle: Long,
    currentCycle: Long,
    currentPhase: Double,
    qrsPhase: Float?
): Boolean {
    if (qrsPhase == null || currentCycle == lastBeepCycle) return false
    if (!currentPhase.isFinite() || !qrsPhase.isFinite()) return false
    return currentPhase >= qrsPhase.toDouble()
}

"""
if "internal fun shouldEmitVentricularQrsBeep(" not in s:
    marker = "internal fun displayedHeartRate("
    if marker not in s:
        raise SystemExit("Could not locate displayedHeartRate insertion point")
    s = s.replace(marker, helper + marker, 1)
engine.write_text(s)

u = ui.read_text()
old = """            var lastCycle = Long.MIN_VALUE
            while (running && appInForeground) {
                withFrameNanos { }
                val rate = if (isPacingScenario(settings)) settings.pacingRate
                    else displayedHeartRate(settings.heartRate, settings.rhythm, settings.completeBlockVentricularRate)
                if (!rate.isFinite() || rate <= 0f) return@LaunchedEffect
                val safeRate = rate.coerceIn(1f, 240f)
                val rrMs = 60000.0 / safeRate.toDouble()
                val nowMs = traceSimulationTimeMs.longValue.toDouble() +
                    traceSimulationTimeFractionMs.floatValue.toDouble()
                val cycle = kotlin.math.floor(nowMs / rrMs).toLong()
                val phase = (nowMs - cycle * rrMs) / rrMs
                val beatNo = Math.floorMod(cycle, Int.MAX_VALUE.toLong()).toInt()
                val qrsPhase = ventricularQrsPhase(settings, beatNo)
                if (lastCycle == Long.MIN_VALUE) lastCycle = cycle
                if (cycle != lastCycle && qrsPhase != null && phase >= qrsPhase) {
                    runCatching { tone?.startTone(ToneGenerator.TONE_PROP_BEEP2, 85) }
                }
                if (cycle != lastCycle) lastCycle = cycle
            }"""
new = """            var lastBeepCycle = Long.MIN_VALUE
            while (running && appInForeground) {
                withFrameNanos { }
                val rate = if (isPacingScenario(settings)) settings.pacingRate
                    else displayedHeartRate(settings.heartRate, settings.rhythm, settings.completeBlockVentricularRate)
                if (!rate.isFinite() || rate <= 0f) return@LaunchedEffect
                val safeRate = rate.coerceIn(1f, 240f)
                val rrMs = 60000.0 / safeRate.toDouble()
                val nowMs = traceSimulationTimeMs.longValue.toDouble() +
                    traceSimulationTimeFractionMs.floatValue.toDouble()
                val cycle = kotlin.math.floor(nowMs / rrMs).toLong()
                val phase = (nowMs - cycle * rrMs) / rrMs
                val beatNo = Math.floorMod(cycle, Int.MAX_VALUE.toLong()).toInt()
                val qrsPhase = ventricularQrsPhase(settings, beatNo)
                if (lastBeepCycle == Long.MIN_VALUE) {
                    // Do not emit a misleading beep when playback starts mid-beat.
                    lastBeepCycle = cycle
                } else if (qrsPhase == null) {
                    // Advance over a beat that has no ventricular activation.
                    lastBeepCycle = cycle
                } else if (shouldEmitVentricularQrsBeep(lastBeepCycle, cycle, phase, qrsPhase)) {
                    runCatching { tone?.startTone(ToneGenerator.TONE_PROP_BEEP2, 85) }
                    lastBeepCycle = cycle
                }
            }"""
if old not in u:
    raise SystemExit("Could not find exact audio timing loop to replace")
u = u.replace(old, new, 1)
ui.write_text(u)

test = root / "app/src/test/java/com/example/ecgsimulator/VentricularQrsAudioGateTest.kt"
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class VentricularQrsAudioGateTest {
    @Test fun waitsUntilQrsPhaseEvenWhenTheCycleHasAlreadyChanged() {
        val lastBeepCycle = 10L
        val currentCycle = 11L
        assertFalse(shouldEmitVentricularQrsBeep(lastBeepCycle, currentCycle, 0.20, 0.50f))
        assertFalse(shouldEmitVentricularQrsBeep(lastBeepCycle, currentCycle, 0.49, 0.50f))
        assertTrue(shouldEmitVentricularQrsBeep(lastBeepCycle, currentCycle, 0.50, 0.50f))
        assertTrue(shouldEmitVentricularQrsBeep(lastBeepCycle, currentCycle, 0.72, 0.50f))
    }

    @Test fun aCycleCanEmitOnlyOnceAfterItsQrsWasRecorded() {
        assertTrue(shouldEmitVentricularQrsBeep(10L, 11L, 0.60, 0.50f))
        assertFalse(shouldEmitVentricularQrsBeep(11L, 11L, 0.80, 0.50f))
    }

    @Test fun droppedVentricularBeatNeverProducesBeep() {
        assertFalse(shouldEmitVentricularQrsBeep(10L, 11L, 0.90, null))
    }

    @Test fun nonFinitePhasesAreRejected() {
        assertFalse(shouldEmitVentricularQrsBeep(10L, 11L, Double.NaN, 0.50f))
        assertFalse(shouldEmitVentricularQrsBeep(10L, 11L, 0.90, Float.NaN))
    }
}
""")
print("Fixed delayed QRS beep detection and added audio gate regression tests.")
