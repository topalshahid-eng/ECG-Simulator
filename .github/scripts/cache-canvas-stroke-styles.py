from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
target = root / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
source = target.read_text(encoding="utf-8")

# drawWithCache already owns the static grid paths. Keep its immutable Stroke
# styles in the same cache so onDrawBehind performs no style allocations.
grid_anchor = """            val minorGridPath = Path()
            val majorGridPath = Path()
"""
grid_replacement = """            val minorGridPath = Path()
            val majorGridPath = Path()
            val minorGridStroke = Stroke(width = 0.4f)
            val majorGridStroke = Stroke(width = 0.9f)
"""
if grid_anchor in source:
    source = source.replace(grid_anchor, grid_replacement, 1)
elif "val minorGridStroke = Stroke(width = 0.4f)" not in source:
    raise SystemExit("Grid stroke cache insertion anchor missing")

source = source.replace(
    "drawPath(minorGridPath, minor, style = Stroke(width = 0.4f))",
    "drawPath(minorGridPath, minor, style = minorGridStroke)", 1
)
source = source.replace(
    "drawPath(majorGridPath, major, style = Stroke(width = 0.9f))",
    "drawPath(majorGridPath, major, style = majorGridStroke)", 1
)

# Canvas trace/calibration styles depend only on density, not on frame data.
density_anchor = """    val density = LocalDensity.current
    val labelPaint = remember(lead, style, density) {
"""
density_replacement = """    val density = LocalDensity.current
    val waveformStroke = remember(density) {
        Stroke(width = with(density) { 1.8.dp.toPx() })
    }
    val calibrationStroke = remember(density) {
        Stroke(width = with(density) { 1.7.dp.toPx() }, cap = StrokeCap.Square)
    }
    val pacingTickHalfHeightPx = with(density) { 15.dp.toPx() }
    val pacingTickStrokeWidthPx = with(density) { 2.2.dp.toPx() }
    val labelPaint = remember(lead, style, density) {
"""
if density_anchor in source:
    source = source.replace(density_anchor, density_replacement, 1)
elif "val waveformStroke = remember(density)" not in source:
    raise SystemExit("Canvas stroke cache insertion anchor missing")

source = source.replace(
    "drawPath(path, trace, style = Stroke(width = 1.8.dp.toPx()))",
    "drawPath(path, trace, style = waveformStroke)", 1
)
source = source.replace(
    "style = Stroke(width = 1.7.dp.toPx(), cap = StrokeCap.Square)",
    "style = calibrationStroke", 1
)
source = source.replace(
    "y = (baseline - 15.dp.toPx()).toFloat()",
    "y = (baseline - pacingTickHalfHeightPx).toFloat()", 1
)
source = source.replace(
    "y = (baseline + 15.dp.toPx()).toFloat()",
    "y = (baseline + pacingTickHalfHeightPx).toFloat()", 1
)
source = source.replace(
    "strokeWidth = 2.2.dp.toPx())",
    "strokeWidth = pacingTickStrokeWidthPx)", 1
)

# Guard against silently missing one of the intended hot-path replacements.
required = [
    "style = minorGridStroke",
    "style = majorGridStroke",
    "style = waveformStroke",
    "style = calibrationStroke",
    "strokeWidth = pacingTickStrokeWidthPx"
]
for token in required:
    if token not in source:
        raise SystemExit("Expected cached drawing style not found: " + token)

if "style = Stroke(width = 1.8.dp.toPx())" in source:
    raise SystemExit("Waveform Stroke allocation remains in draw loop")
if "style = Stroke(width = 1.7.dp.toPx(), cap = StrokeCap.Square)" in source:
    raise SystemExit("Calibration Stroke allocation remains in draw loop")

target.write_text(source, encoding="utf-8")
print("Cached grid, waveform and calibration Stroke styles; hoisted pacing marker geometry out of the per-marker loop.")
