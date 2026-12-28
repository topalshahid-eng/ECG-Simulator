from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
ui = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
canvas = root / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
s = ui.read_text(encoding="utf-8")

# Remove the separate metric row created by the previous patch.
start_marker = "                BoxWithConstraints(Modifier.fillMaxWidth().onGloballyPositioned {"
start = s.find(start_marker)
if start < 0:
    raise SystemExit("Separate metric row not found")
end_marker = "\n                        }\n                        LeadGrid(activeLeadSet"
end = s.find(end_marker, start)
if end < 0:
    raise SystemExit("Metric row end / LeadGrid boundary not found")
s = s[:start] + s[end + len("\n                        }"):]

# Insert metrics immediately before the closing brace of the left selector row.
right_controls = "Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {"
right_at = s.find(right_controls)
if right_at < 0:
    raise SystemExit("Right-side speed/gain controls row not found")
selector_close = s.rfind("}", 0, right_at)
if selector_close < 0:
    raise SystemExit("Lead selector row closing brace not found")
metrics = """
                                orderedSelectedMetrics.forEach { metric ->
                                    MetricCard(metric.title, metric.value, metric.unit, Modifier.width(58.dp), metric.color)
                                }
                                if (orderedSelectedMetrics.isEmpty()) {
                                    MetricCard("Выбор", "⚙", "", Modifier.width(58.dp).clickable { metricPickerExpanded = true }, Color(0xFF72E8D0))
                                } else {
                                    MetricCard("⚙", "•••", "", Modifier.width(42.dp).clickable { metricPickerExpanded = true }, Color(0xFF72E8D0))
                                }
"""
s = s[:selector_close] + metrics + s[selector_close:]

# Keep screenshot cropping aligned with the combined row.
old = "Modifier.weight(1f).horizontalScroll(rememberScrollState()),"
new = """Modifier.weight(1f).horizontalScroll(rememberScrollState()).onGloballyPositioned {
                                    val location = IntArray(2)
                                    composeView.getLocationInWindow(location)
                                    screenshotTop = (it.positionInWindow().y - location[1]).roundToInt()
                                },"""
if s.count(old) != 1:
    raise SystemExit(f"Scrollable lead selector modifier expected once, found {s.count(old)}")
s = s.replace(old, new, 1)

# Reduce selector chip height by 25% and trim the enclosing monitor padding.
if s.count("modifier = Modifier.height(28.dp),") < 3:
    raise SystemExit("Expected three lead selector chips")
s = s.replace("modifier = Modifier.height(28.dp),", "modifier = Modifier.height(21.dp),", 3)
s = s.replace(".padding(7.dp),", ".padding(5.dp),", 1)
s = s.replace("verticalArrangement = Arrangement.spacedBy(5.dp)", "verticalArrangement = Arrangement.spacedBy(4.dp)", 1)
ui.write_text(s, encoding="utf-8")

c = canvas.read_text(encoding="utf-8")
old_height = ".heightIn(min = if (LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE) 26.dp else 32.dp)"
new_height = ".heightIn(min = if (LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE) 20.dp else 32.dp)"
if c.count(old_height) != 1:
    raise SystemExit("MetricCard height expression not found exactly once")
c = c.replace(old_height, new_height, 1)
c = c.replace(".padding(horizontal = 5.dp, vertical = 3.dp)", ".padding(horizontal = 4.dp, vertical = 2.dp)", 1)
c = c.replace("fontSize = 12.sp, fontWeight = FontWeight.Bold", "fontSize = 10.sp, fontWeight = FontWeight.Bold", 1)
canvas.write_text(c, encoding="utf-8")
print("Combined lead selectors and metric cards into one horizontal row; reduced its landscape height by about 25%.")
