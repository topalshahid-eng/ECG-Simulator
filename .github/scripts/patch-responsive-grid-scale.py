from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
path = root / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
source = path.read_text(encoding="utf-8")

old_grid = "            val gridStep = 8.dp.toPx()\n"
new_grid = """            // Multi-lead panels are much shorter than the full-screen trace.
            // Fit the grid unit to the actual canvas height so the waveform,
            // calibration pulse and grid always use one shared vertical scale.
            val gridStep = minOf(
                8.dp.toPx(),
                size.height / (settings.gain.coerceIn(5f, 20f) * 3.2f)
            ).coerceAtLeast(0.5f)
"""
old_trace = "        val small = 8.dp.toPx()\n"
new_trace = """        // Use the exact same adaptive grid unit as drawWithCache above.
        // This prevents clipping/mismatched scale in 12, right and dorsal lead sets.
        val small = minOf(
            8.dp.toPx(),
            size.height / (settings.gain.coerceIn(5f, 20f) * 3.2f)
        ).coerceAtLeast(0.5f)
"""
if source.count(old_grid) != 1:
    raise SystemExit(f"Expected one grid unit declaration, found {source.count(old_grid)}")
if source.count(old_trace) != 1:
    raise SystemExit(f"Expected one trace unit declaration, found {source.count(old_trace)}")
source = source.replace(old_grid, new_grid, 1).replace(old_trace, new_trace, 1)
path.write_text(source, encoding="utf-8")
print("Applied adaptive shared grid/waveform scaling.")
