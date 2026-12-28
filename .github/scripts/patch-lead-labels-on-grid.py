from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
path = root / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
source = path.read_text(encoding="utf-8")

imports = "import androidx.compose.ui.graphics.drawscope.Stroke\n"
new_imports = imports + "import androidx.compose.ui.graphics.nativeCanvas\nimport androidx.compose.ui.graphics.toArgb\nimport android.graphics.Paint as NativePaint\n"
if source.count(imports) != 1:
    raise SystemExit("Could not identify the Compose drawing imports")
if "import android.graphics.Paint as NativePaint" not in source:
    source = source.replace(imports, new_imports, 1)

old_label = '''                            Text(lead, color = Color(0xFF75E8C2), fontSize = if (compactLandscape) 8.sp else 10.sp, fontWeight = FontWeight.Bold, lineHeight = if (compactLandscape) 9.sp else 12.sp)
                            EcgTrace(Modifier.fillMaxWidth().height(traceHeight), settings, lead, running, style, simulationTimeMs, language, simulationTimeFractionMs)
'''
old_expanded_label = '''                        Text(
                            "${tr("Отведение", language)} ${expandedLead}",
                            color = if (displayStyle == DisplayStyle.MONITOR) Color(0xFF72E8D0) else Color(0xFF7D202B),
                            fontSize = 16.sp,
                            fontWeight = FontWeight.Bold
                        )
                        Spacer(Modifier.height(6.dp))
'''
new_label = '''                            EcgTrace(Modifier.fillMaxWidth().height(traceHeight), settings, lead, running, style, simulationTimeMs, language, simulationTimeFractionMs)
'''
if source.count(old_label) != 1:
    raise SystemExit(f"Expected one lead-grid heading, found {source.count(old_label)}")
source = source.replace(old_label, new_label, 1)

if source.count(old_expanded_label) != 1:
    raise SystemExit(f"Expected one expanded lead heading, found {source.count(old_expanded_label)}")
source = source.replace(old_expanded_label, "", 1)

marker = '''            }
        }
    }
}

internal fun ecgMillimetersToPx'''
overlay = '''            }
        }

        // Draw the lead identifier directly on the ECG grid, like a printed
        // ECG strip. Keep it in the trace canvas so every lead layout,
        // including the enlarged single-lead view, uses the same placement.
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
if source.count(marker) != 1:
    raise SystemExit(f"Could not locate end of ECG trace drawing block ({source.count(marker)})")
source = source.replace(marker, overlay, 1)
path.write_text(source, encoding="utf-8")
print("Placed lead identifiers directly on the ECG grid and removed separate lead headings.")
