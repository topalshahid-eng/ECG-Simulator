from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
source_path = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
target_path = root / "app/src/main/java/com/example/ecgsimulator/EcgMetricModels.kt"

source = source_path.read_text(encoding="utf-8")
if target_path.exists():
    if "internal data class MainMetric" in target_path.read_text(encoding="utf-8"):
        print("Metric models already extracted; no changes needed.")
        raise SystemExit(0)
    raise SystemExit("Refusing to overwrite an existing metric models file.")

function_block = """                fun metricColor(v: Float?, low: Float, high: Float, criticalLow: Float, criticalHigh: Float): Color {
                    if (v == null || !v.isFinite()) return Color(0xFF9E9E9E)
                    return when {
                        v < criticalLow || v > criticalHigh -> Color(0xFFEF5350)
                        v < low || v > high -> Color(0xFFFFA726)
                        else -> Color(0xFFEAF6FF)
                    }
                }
"""
data_class_block = """                data class MainMetric(val id: String, val title: String, val value: String, val unit: String, val color: Color)
"""

if source.count(function_block) != 1:
    raise SystemExit("Expected exactly one local metricColor function; source was not changed.")
if source.count(data_class_block) != 1:
    raise SystemExit("Expected exactly one local MainMetric declaration; source was not changed.")

source = source.replace(function_block, "", 1)
source = source.replace(data_class_block, "", 1)
source_path.write_text(source, encoding="utf-8")

target_path.write_text("""package com.example.ecgsimulator

import androidx.compose.ui.graphics.Color

// Shared presentation model for the monitor's selectable metric cards.
internal data class MainMetric(
    val id: String,
    val title: String,
    val value: String,
    val unit: String,
    val color: Color
)

// Keep the established monitor thresholds and colors unchanged.
internal fun metricColor(
    value: Float?,
    low: Float,
    high: Float,
    criticalLow: Float,
    criticalHigh: Float
): Color {
    if (value == null || !value.isFinite()) return Color(0xFF9E9E9E)
    return when {
        value < criticalLow || value > criticalHigh -> Color(0xFFEF5350)
        value < low || value > high -> Color(0xFFFFA726)
        else -> Color(0xFFEAF6FF)
    }
}
""", encoding="utf-8")
print("Extracted metric card model and color thresholds to EcgMetricModels.kt")
