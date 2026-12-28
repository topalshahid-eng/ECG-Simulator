from pathlib import Path
import os
import re

root = Path(os.environ["PROJECT_ROOT"])
canvas_path = root / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
ui_path = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"

canvas = canvas_path.read_text(encoding="utf-8")
ui = ui_path.read_text(encoding="utf-8")

# Canvas text support for drawing the lead name directly on the ECG grid.
imports = "import androidx.compose.ui.graphics.drawscope.Stroke\n"
new_imports = imports + "import androidx.compose.ui.graphics.nativeCanvas\nimport androidx.compose.ui.graphics.toArgb\nimport android.graphics.Paint as NativePaint\n"
if "import android.graphics.Paint as NativePaint" not in canvas:
    if canvas.count(imports) != 1:
        raise SystemExit("Could not identify the Compose drawing imports")
    canvas = canvas.replace(imports, new_imports, 1)

# Remove the old label rendered as a separate Compose row above each trace.
canvas, grid_heading_count = re.subn(
    r"(?m)^[ \t]*Text\(lead, color = Color\(0xFF75E8C2\),[^\n]*\n",
    "",
    canvas,
)
if grid_heading_count != 1:
    raise SystemExit(f"Expected to remove one old label above each grid trace, removed {grid_heading_count}")

# Remove the separate heading above the enlarged trace as well.
fullscreen_heading = '''                        Text(
                            "${tr("Отведение", language)} ${expandedLead}",
                            color = if (displayStyle == DisplayStyle.MONITOR) Color(0xFF72E8D0) else Color(0xFF7D202B),
                            fontSize = 16.sp,
                            fontWeight = FontWeight.Bold
                        )
                        Spacer(Modifier.height(6.dp))
'''
if ui.count(fullscreen_heading) != 1:
    raise SystemExit(f"Expected one fullscreen lead heading, found {ui.count(fullscreen_heading)}")
ui = ui.replace(fullscreen_heading, "", 1)

# Draw one compact lead identifier inside the upper-left corner of each trace.
marker = '''            }
        }
    }
}

internal fun ecgMillimetersToPx'''
overlay = '''            }
        }

        // Draw the lead identifier directly on the ECG grid.
        val labelText = lead
        val labelPaint = NativePaint(NativePaint.ANTI_ALIAS_FLAG).apply {
            color = (if (style == DisplayStyle.MONITOR) Color(0xFF8CFFE0) else Color(0xFF8F2634)).toArgb()
            textSize = 10.sp.toPx()
            typeface = android.graphics.Typeface.create("sans-serif", android.graphics.Typeface.BOLD)
        }
        val labelWidth = labelPaint.measureText(labelText)
        val labelLeft = 4.dp.toPx()
        val labelTop = 3.dp.toPx()
        val labelHeight = 16.dp.toPx()
        drawRoundRect(
            color = if (style == DisplayStyle.MONITOR) Color(0xCC07150F) else Color(0xEFFFF8F5),
            topLeft = Offset(labelLeft, labelTop),
            size = androidx.compose.ui.geometry.Size(labelWidth + 9.dp.toPx(), labelHeight),
            cornerRadius = androidx.compose.ui.geometry.CornerRadius(3.dp.toPx())
        )
        drawContext.canvas.nativeCanvas.drawText(
            labelText,
            labelLeft + 4.dp.toPx(),
            labelTop + 11.5.dp.toPx(),
            labelPaint
        )
    }
}

internal fun ecgMillimetersToPx'''
if canvas.count(marker) != 1:
    raise SystemExit(f"Could not locate ECG trace drawing block ({canvas.count(marker)})")
canvas = canvas.replace(marker, overlay, 1)

canvas_path.write_text(canvas, encoding="utf-8")
ui_path.write_text(ui, encoding="utf-8")
print("Removed both separate lead headings; each trace now has only its in-grid identifier.")
