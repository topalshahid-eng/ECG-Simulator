from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
engine = root / "app/src/main/java/com/example/ecgsimulator/EcgEngine.kt"
ui = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
source = engine.read_text(encoding="utf-8")

helper = """
internal data class SimulationClockAdvance(
    val timeMs: Long,
    val fractionalNanos: Long
)

/**
 * Advances the ECG display clock without dropping sub-millisecond frame time.
 * elapsedNanos is bounded to one second to prevent a resumed/stalled frame
 * from making the trace jump across a large section of paper.
 */
internal fun advanceSimulationClock(
    currentTimeMs: Long,
    fractionalNanos: Long,
    elapsedNanos: Long
): SimulationClockAdvance {
    val safeFraction = fractionalNanos.coerceIn(0L, 999_999L)
    val safeElapsed = elapsedNanos.coerceIn(0L, 1_000_000_000L)
    val accumulated = safeFraction + safeElapsed
    return SimulationClockAdvance(
        timeMs = safeAdvanceSimulationTime(currentTimeMs, accumulated / 1_000_000L),
        fractionalNanos = accumulated % 1_000_000L
    )
}

"""
marker = "internal fun pacingCursorTimeMs("
if "internal fun advanceSimulationClock(" not in source:
    if source.count(marker) != 1:
        raise SystemExit("Cannot locate stable simulation-clock helper insertion point")
    source = source.replace(marker, helper + marker, 1)
    engine.write_text(source, encoding="utf-8")

ui_source = ui.read_text(encoding="utf-8")
old = """                val accumulatedNanos = fractionalNanos + elapsedNanos
      val nextTraceTimeMs = safeAdvanceSimulationTime(
          traceSimulationTimeMs.longValue, accumulatedNanos / 1_000_000L
      )
      traceSimulationTimeMs.longValue = nextTraceTimeMs
      fractionalNanos = accumulatedNanos % 1_000_000L
      traceSimulationTimeFractionMs.floatValue = fractionalNanos / 1_000_000f
"""
new = """                val advancedClock = advanceSimulationClock(
                    traceSimulationTimeMs.longValue,
                    fractionalNanos,
                    elapsedNanos
                )
                val nextTraceTimeMs = advancedClock.timeMs
                traceSimulationTimeMs.longValue = nextTraceTimeMs
                fractionalNanos = advancedClock.fractionalNanos
                traceSimulationTimeFractionMs.floatValue = fractionalNanos / 1_000_000f
"""
if old in ui_source:
    ui_source = ui_source.replace(old, new, 1)
elif "advanceSimulationClock(" not in ui_source:
    raise SystemExit("Could not find exact frame clock accumulator block in EcgUi.kt")
ui.write_text(ui_source, encoding="utf-8")

test = root / "app/src/test/java/com/example/ecgsimulator/SimulationClockRefreshRateTest.kt"
test.parent.mkdir(parents=True, exist_ok=True)
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** Frame-clock precision and recovery checks for the animated ECG paper sweep. */
class SimulationClockRefreshRateTest {
    private fun runFrames(frameNanos: Long, frameCount: Int): SimulationClockAdvance {
        var clock = SimulationClockAdvance(0L, 0L)
        repeat(frameCount) {
            clock = advanceSimulationClock(clock.timeMs, clock.fractionalNanos, frameNanos)
        }
        return clock
    }

    @Test
    fun sixtyHzFramesDoNotLoseFractionalMilliseconds() {
        val clock = runFrames(16_666_667L, 3_600)
        val actualNanos = clock.timeMs * 1_000_000L + clock.fractionalNanos
        val expectedNanos = 16_666_667L * 3_600L
        assertEquals(expectedNanos, actualNanos)
        assertEquals(60_000L, clock.timeMs)
    }

    @Test
    fun ninetyAndOneHundredTwentyHzProduceTheSameElapsedTime() {
        val at90Hz = runFrames(11_111_111L, 5_400)
        val at120Hz = runFrames(8_333_333L, 7_200)
        val elapsed90 = at90Hz.timeMs * 1_000_000L + at90Hz.fractionalNanos
        val elapsed120 = at120Hz.timeMs * 1_000_000L + at120Hz.fractionalNanos
        assertTrue(kotlin.math.abs(elapsed90 - 60_000_000_000L) <= 60_000L)
        assertTrue(kotlin.math.abs(elapsed120 - 60_000_000_000L) <= 60_000L)
        assertTrue(kotlin.math.abs(elapsed90 - elapsed120) <= 120_000L)
    }

    @Test
    fun irregularFrameDurationsPreserveTheirTotalElapsedTime() {
        val frames = listOf(8_000_000L, 24_000_000L, 12_500_000L, 16_700_000L, 5_000_000L)
        var clock = SimulationClockAdvance(0L, 0L)
        repeat(1_000) {
            for (delta in frames) {
                clock = advanceSimulationClock(clock.timeMs, clock.fractionalNanos, delta)
            }
        }
        val actual = clock.timeMs * 1_000_000L + clock.fractionalNanos
        assertEquals(frames.sum() * 1_000L, actual)
    }

    @Test
    fun longPauseIsCappedAndDoesNotCreateAnInstantPaperJump() {
        val clock = advanceSimulationClock(5_000L, 750_000L, 8_000_000_000L)
        assertEquals(6_000L, clock.timeMs)
        assertEquals(750_000L, clock.fractionalNanos)
    }

    @Test
    fun negativeAndOverflowingClockInputsRemainSafe() {
        val negative = advanceSimulationClock(-50L, -10L, -1L)
        assertEquals(0L, negative.timeMs)
        assertEquals(0L, negative.fractionalNanos)

        val overflow = advanceSimulationClock(Long.MAX_VALUE - 2L, 900_000L, 10_000_000L)
        assertEquals(Long.MAX_VALUE, overflow.timeMs)
        assertTrue(overflow.fractionalNanos in 0L..999_999L)
    }
}
""", encoding="utf-8")
print("Added deterministic frame-clock accumulator and 5 refresh-rate/jank regression tests.")
