from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
ui = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
canvas = root / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
s = ui.read_text(encoding="utf-8")

# Remove the former standalone metric strip so the monitor has only one control row.
metric_start = "                BoxWithConstraints(Modifier.fillMaxWidth().onGloballyPositioned {"
start = s.find(metric_start)
if start < 0:
    raise SystemExit("Standalone metric strip start not found")
lead_grid = "                        LeadGrid(activeLeadSet"
end = s.find(lead_grid, start)
if end < 0:
    raise SystemExit("LeadGrid boundary not found")
metric_block = s[start:end]
if "orderedSelectedMetrics" not in metric_block:
    raise SystemExit("Metric strip content not found")
s = s[:start] + s[end:]

# Insert metric cards before the closing brace of the lead-selector scroller.
dorsal_at = s.find('selected = leadDisplayMode == "dorsal"')
if dorsal_at < 0:
    print("DEBUG_SELECTOR_LINES", [line.strip() for line in s.splitlines() if "leadDisplayMode" in line or "Дорс" in line][:40])
    raise SystemExit("Dorsal lead selector not found")
chip_end = s.find("\\n                                )", dorsal_at)
if chip_end < 0:
    raise SystemExit("Dorsal chip end not found")
row_end = s.find("\\n                            }", chip_end)
if row_end < 0:
    raise SystemExit("Lead selector row end not found")
compact_cards = """
                                orderedSelectedMetrics.forEach { metric ->
                                    MetricCard(metric.title, metric.value, metric.unit, Modifier.width(48.dp), metric.color)
                                }
                                MetricCard(
                                    if (orderedSelectedMetrics.size > 5) "Ещё" else "⚙",
                                    if (orderedSelectedMetrics.size > 5) "+${orderedSelectedMetrics.size - 5}" else "•••",
                                    "",
                                    Modifier.width(42.dp).clickable { metricPickerExpanded = true },
                                    Color(0xFF72E8D0)
                                )
"""
s = s[:row_end] + compact_cards + s[row_end:]

# The combined selector + metrics strip scrolls horizontally without creating a second row.
old_scroll = "Modifier.weight(1f).horizontalScroll(rememberScrollState()),"
if s.count(old_scroll) != 1:
    raise SystemExit("Lead selector horizontal scroll modifier not found exactly once")
s = s.replace(old_scroll, "Modifier.weight(1f).horizontalScroll(rememberScrollState()),", 1)

# Reduce selector chips and monitor padding by a further 25% in landscape.
s = s.replace("modifier = Modifier.height(28.dp),", "modifier = Modifier.height(if (compactLandscape) 21.dp else 28.dp),", 3)
s = s.replace(".padding(7.dp),\n                        verticalArrangement = Arrangement.spacedBy(5.dp)", ".padding(if (compactLandscape) 5.dp else 7.dp),\n                        verticalArrangement = Arrangement.spacedBy(if (compactLandscape) 3.dp else 5.dp)", 1)

# Keep metric cards compact enough to sit alongside the selectors.
c = canvas.read_text(encoding="utf-8")
c = c.replace(
    ".heightIn(min = if (LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE) 26.dp else 32.dp)",
    ".heightIn(min = if (LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE) 20.dp else 32.dp)",
    1
)
c = c.replace(".padding(horizontal = 5.dp, vertical = 3.dp)", ".padding(horizontal = 3.dp, vertical = 1.dp)", 1)
canvas.write_text(c, encoding="utf-8")
ui.write_text(s, encoding="utf-8")
print("Placed lead selectors and metric cards in one horizontally scrolling row; reduced landscape row height by about 25%.")
