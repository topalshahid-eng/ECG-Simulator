from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
canvas = root / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
text = canvas.read_text()

old = """        val columns = when {
            fontScale >= 1.50f -> minOf(widthColumns, 2)
            fontScale >= 1.25f -> minOf(widthColumns, 3)
            else -> widthColumns
        }"""
new = """        // A 12-lead monitor in landscape must retain four columns on phones.
        // The panels are sized from the available width below; reducing the
        // column count here incorrectly turns the requested 4x3 grid into 3x4.
        val columns = if (compactLandscape && leads.size == 12) {
            4
        } else when {
            fontScale >= 1.50f -> minOf(widthColumns, 2)
            fontScale >= 1.25f -> minOf(widthColumns, 3)
            else -> widthColumns
        }"""

if new not in text:
    if old not in text:
        raise SystemExit("Adaptive lead column selection anchor not found")
    canvas.write_text(text.replace(old, new, 1))
