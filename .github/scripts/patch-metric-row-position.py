from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
ui = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
canvas = root / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
s = ui.read_text(encoding="utf-8")

# Remove only the standalone metric strip; keep its settings dialog and surrounding monitor layout.
slot_marker = "val slots = ((maxWidth + 4.dp) / 64.dp).toInt()"
slot_at = s.find(slot_marker)
if slot_at < 0:
    raise SystemExit("Metric strip slot calculation not found")
metric_start = s.rfind("BoxWithConstraints(Modifier.fillMaxWidth().onGloballyPositioned {", 0, slot_at)
if metric_start < 0:
    raise SystemExit("Metric strip container not found")
metric_end_marker = "\\n                }\\n                if (metricPickerExpanded)"
metric_end = s.find(metric_end_marker, slot_at)
if metric_end < 0:
    raise SystemExit("Metric strip end before its settings dialog not found")
s = s[:metric_start] + s[metric_end + len("\\n                }"):]

# Append the selected metric cards to the existing lead selector row (12 / Right / Dorsal).
dorsal_at = s.find('selected = leadDisplayMode == "dorsal"')
if dorsal_at < 0:
    raise SystemExit("Dorsal lead selector not found")
chip_end = s.find("\\n                                )", dorsal_at)
if chip_end < 0:
    raise SystemExit("Dorsal selector chip end not found")
row_end = s.find("\\n                            }", chip_end)
if row_end < 0:
    raise SystemExit("Lead selector row end not found")
cards = """
                                orderedSelectedMetrics.forEach { metric ->
                                    MetricCard(metric.title, metric.value, metric.unit, Modifier.width(48.dp), metric.color)
                                }
                                MetricCard(
                                    if (orderedSelectedMetrics.size > 5) "Ещё" else "⚙",
                                    if (orderedSelectedMetrics.size > 5) "+${orderedSelectedMetrics.size - 5}" else "•••",
                                    "",
                                    Modifier.width(42.dp).clickable { metricPickerExpanded = true },
                                    Color(0xFF72E8D0)
                                )"""
s = s[:row_end] + cards + s[row_end:]

# Track the combined row for clean ECG photo cropping.
old = "Modifier.weight(1f).horizontalScroll(rememberScrollState()),"
new = """Modifier.weight(1f).horizontalScroll(rememberScrollState()).onGloballyPositioned {
                                    val location = IntArray(2)
                                    composeView.getLocationInWindow(location)
                                    screenshotTop = (it.positionInWindow().y - location[1]).roundToInt()
                                },"""
if s.count(old) != 1:
    raise SystemExit(f"Lead selector scroll modifier expected once, found {s.count(old)}")
s = s.replace(old, new, 1)

# Reduce the one combined row's height by about 25% in landscape.
s = s.replace("modifier = Modifier.height(28.dp),", "modifier = Modifier.height(if (compactLandscape) 21.dp else 28.dp),", 3)
s = s.replace(
    ".padding(7.dp),\n                        verticalArrangement = Arrangement.spacedBy(5.dp)",
    ".padding(if (compactLandscape) 5.dp else 7.dp),\n                        verticalArrangement = Arrangement.spacedBy(if (compactLandscape) 3.dp else 5.dp)",
    1
)

c = canvas.read_text(encoding="utf-8")
c = c.replace(
    ".heightIn(min = if (LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE) 26.dp else 32.dp)",
    ".heightIn(min = if (LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE) 20.dp else 32.dp)",
    1
)
c = c.replace(".padding(horizontal = 5.dp, vertical = 3.dp)", ".padding(horizontal = 3.dp, vertical = 1.dp)", 1)
canvas.write_text(c, encoding="utf-8")
ui.write_text(s, encoding="utf-8")
print("Merged metric cards into the existing lead selector row; removed the standalone metric strip and reduced landscape height by about 25%.")
