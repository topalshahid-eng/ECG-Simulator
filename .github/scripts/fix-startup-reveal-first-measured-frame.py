#!/usr/bin/env python3
from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])

def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text()
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"Expected exactly one patch target in {path}, found {count}")
    path.write_text(text.replace(old, new, 1))

session = root / "app/src/main/java/com/example/ecgsimulator/EcgStartupRevealSession.kt"
replace_once(
    session,
    """            // Start the sweep on the first frame, not after waveform prewarming.
            revealStartNanos = nowNanos.coerceAtLeast(1L)
""",
    """            // Do not start the reveal clock during composition. The first actual
            // Canvas draw starts it after this viewport has a measured width.
"""
)
replace_once(
    session,
    """    fun revealFrontPx(widthPx: Float, sweepSpeedPxPerSecond: Float, nowNanos: Long = System.nanoTime()): Float {
        if (complete) return 0f
        val started = revealStartNanos
        if (started == 0L || !sweepSpeedPxPerSecond.isFinite() || sweepSpeedPxPerSecond <= 0f) return widthPx
        val elapsedSeconds = ((nowNanos - started).coerceAtLeast(0L)).toDouble() / 1_000_000_000.0
        return (widthPx - elapsedSeconds * sweepSpeedPxPerSecond.toDouble()).toFloat().coerceIn(0f, widthPx)
    }
""",
    """    @Synchronized
    fun revealFrontPx(widthPx: Float, sweepSpeedPxPerSecond: Float, nowNanos: Long = System.nanoTime()): Float {
        if (complete) return 0f
        if (!widthPx.isFinite() || widthPx <= 0f ||
            !sweepSpeedPxPerSecond.isFinite() || sweepSpeedPxPerSecond <= 0f) return widthPx.coerceAtLeast(0f)

        // Start at the right edge on the first actual Canvas draw, not when
        // Compose creates the session. Composition, layout and profile prewarming
        // must not consume the reveal before the viewport is displayed.
        if (revealStartNanos == 0L) revealStartNanos = nowNanos.coerceAtLeast(1L)
        val elapsedSeconds = ((nowNanos - revealStartNanos).coerceAtLeast(0L)).toDouble() / 1_000_000_000.0
        return (widthPx - elapsedSeconds * sweepSpeedPxPerSecond.toDouble()).toFloat().coerceIn(0f, widthPx)
    }
"""
)

tests = root / "app/src/test/java/com/example/ecgsimulator/EcgStartupRevealSessionTest.kt"
replace_once(
    tests,
    """    fun revealAndPaperMotionStartImmediatelyWithoutWaitingForProfiles() {
        val session = EcgStartupRevealSession(setOf("I", "II"))
        session.begin(0, nowNanos = 2_000_000_000L)
        assertEquals(500f, session.revealFrontPx(500f, 200f, 2_000_000_000L), 0.001f)
        assertEquals(400f, session.revealFrontPx(500f, 200f, 2_500_000_000L), 0.001f)
        assertEquals(0f, session.revealFrontPx(500f, 200f, 4_500_000_000L), 0.001f)
        assertFalse(session.isBeatReady(0))
    }
""",
    """    fun revealStartsAtRightEdgeOnFirstMeasuredCanvasFrame() {
        val session = EcgStartupRevealSession(setOf("I", "II"))
        session.begin(0, nowNanos = 2_000_000_000L)

        // Composition, layout and prewarming do not move the reveal front.
        assertEquals(500f, session.revealFrontPx(500f, 200f, 5_000_000_000L), 0.001f)
        assertEquals(400f, session.revealFrontPx(500f, 200f, 5_500_000_000L), 0.001f)
        assertEquals(0f, session.revealFrontPx(500f, 200f, 7_500_000_000L), 0.001f)
        assertFalse(session.isBeatReady(0))
    }

    @Test
    fun invalidViewportDoesNotConsumeRevealTime() {
        val session = EcgStartupRevealSession(setOf("I"))
        session.begin(0, nowNanos = 1_000_000_000L)
        assertEquals(0f, session.revealFrontPx(0f, 200f, 4_000_000_000L), 0.001f)
        assertEquals(320f, session.revealFrontPx(320f, 200f, 5_000_000_000L), 0.001f)
        assertEquals(220f, session.revealFrontPx(320f, 200f, 5_500_000_000L), 0.001f)
    }
"""
)

gradle = root / "app/build.gradle.kts"
replace_once(gradle, 'versionCode = 278', 'versionCode = 279')
replace_once(gradle, 'versionName = "1.1.168"', 'versionName = "1.1.169"')
print("Startup reveal clock now starts on the first measured Canvas frame; regression tests and version 1.1.169 applied.")
