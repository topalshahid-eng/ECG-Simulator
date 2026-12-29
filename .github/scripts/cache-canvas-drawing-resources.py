from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
target = root / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
source = target.read_text(encoding="utf-8")

anchor = """    val waveformPath = remember { Path() }
    Canvas(cachedGridModifier) {
"""
replacement = """    val waveformPath = remember { Path() }
    val calibrationPath = remember { Path() }
    // Reuse the native text paint and measured label width across display frames.
    val density = LocalDensity.current
    val labelPaint = remember(lead, style, density) {
        NativePaint(NativePaint.ANTI_ALIAS_FLAG).apply {
            color = (if (style == DisplayStyle.MONITOR) Color(0xFF8CFFE0) else Color(0xFF8F2634)).toArgb()
            textSize = with(density) { 10.sp.toPx() }
            typeface = android.graphics.Typeface.create("sans-serif", android.graphics.Typeface.BOLD)
        }
    }
    val labelWidth = remember(lead, labelPaint) { labelPaint.measureText(lead) }
    Canvas(cachedGridModifier) {
"""
if anchor in source:
    source = source.replace(anchor, replacement, 1)
elif "val calibrationPath = remember { Path() }" not in source:
    raise SystemExit("Canvas resource insertion anchor missing")

old_cal = """        val calibrationPath = Path().apply {
            moveTo(calibrationLeft, baseline)
            lineTo(calibrationLeft + small, baseline)
            lineTo(calibrationLeft + small, calibrationTop)
            lineTo(calibrationRight - small, calibrationTop)
            lineTo(calibrationRight - small, baseline)
            lineTo(calibrationRight, baseline)
        }
"""
new_cal = """        calibrationPath.reset()
        calibrationPath.moveTo(calibrationLeft, baseline)
        calibrationPath.lineTo(calibrationLeft + small, baseline)
        calibrationPath.lineTo(calibrationLeft + small, calibrationTop)
        calibrationPath.lineTo(calibrationRight - small, calibrationTop)
        calibrationPath.lineTo(calibrationRight - small, baseline)
        calibrationPath.lineTo(calibrationRight, baseline)
"""
if old_cal in source:
    source = source.replace(old_cal, new_cal, 1)
elif "calibrationPath.reset()" not in source:
    raise SystemExit("Calibration path allocation anchor missing")

old_label = """        val labelText = lead
        val labelPaint = NativePaint(NativePaint.ANTI_ALIAS_FLAG).apply {
            color = (if (style == DisplayStyle.MONITOR) Color(0xFF8CFFE0) else Color(0xFF8F2634)).toArgb()
            textSize = 10.sp.toPx()
            typeface = android.graphics.Typeface.create("sans-serif", android.graphics.Typeface.BOLD)
        }
        val labelWidth = labelPaint.measureText(labelText)
"""
new_label = """        val labelText = lead
"""
if old_label in source:
    source = source.replace(old_label, new_label, 1)
elif "val labelText = lead" not in source:
    raise SystemExit("Lead label paint allocation anchor missing")

target.write_text(source, encoding="utf-8")
print("Cached calibration Path and lead-label NativePaint/measurement outside the per-frame Canvas draw.")
