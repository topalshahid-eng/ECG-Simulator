from pathlib import Path
import os

root = Path(os.environ.get("PROJECT_ROOT", "source"))
matches = list(root.rglob("EcgCanvas.kt"))
if len(matches) != 1:
    raise SystemExit(f"Expected one EcgCanvas.kt, found {len(matches)}")
path = matches[0]
text = path.read_text()
old = """    // Start warming the currently visible beat range as soon as a trace/cache
    // is composed. The calculation mirrors the Canvas timebase exactly:
    // offset / beatWidth = elapsedMs * bpm / 60000, independent of grid scale.
    // LaunchedEffect reads the high-frequency clock without subscribing the
    // whole composition to its frame-by-frame updates.
    LaunchedEffect(waveformCache) {
        val rate = if (isPacingScenario(settings)) settings.pacingRate
            else displayedHeartRate(settings.heartRate, settings.rhythm, settings.completeBlockVentricularRate)
        val safeRate = if (rate.isFinite()) rate.coerceIn(1f, 300f) else 60f
        val nowMs = simulationTimeMs.value.coerceAtLeast(0L).toDouble() +
            simulationTimeFractionMs.value.coerceIn(0f, 0.999999f).toDouble()
        val firstVisibleBeat = kotlin.math.floor(nowMs * safeRate.toDouble() / 60000.0)
            .toLong().coerceIn(0L, Int.MAX_VALUE.toLong()).toInt()
        waveformCache.prewarm(firstVisibleBeat, 8)
    }
"""
new = """    // Queue the visible beat profiles as a synchronous Compose side effect:
    // DisposableEffect runs after composition is applied and before the next
    // frame is drawn. Unlike LaunchedEffect, this does not wait for coroutine
    // dispatch, reducing the cold-cache window on startup and settings changes.
    // Reading State here does not subscribe composition to the high-frequency clock.
    DisposableEffect(waveformCache) {
        val rate = if (isPacingScenario(settings)) settings.pacingRate
            else displayedHeartRate(settings.heartRate, settings.rhythm, settings.completeBlockVentricularRate)
        val safeRate = if (rate.isFinite()) rate.coerceIn(1f, 300f) else 60f
        val nowMs = simulationTimeMs.value.coerceAtLeast(0L).toDouble() +
            simulationTimeFractionMs.value.coerceIn(0f, 0.999999f).toDouble()
        val firstVisibleBeat = kotlin.math.floor(nowMs * safeRate.toDouble() / 60000.0)
            .toLong().coerceIn(0L, Int.MAX_VALUE.toLong()).toInt()
        waveformCache.prewarm(firstVisibleBeat, 8)
        onDispose { }
    }
"""
if text.count(old) != 1:
    raise SystemExit(f"Expected exact prewarm effect once, found {text.count(old)}")
path.write_text(text.replace(old, new))
