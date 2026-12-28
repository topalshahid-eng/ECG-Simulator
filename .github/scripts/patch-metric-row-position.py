from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
ui = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
canvas = root / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
s = ui.read_text(encoding="utf-8")

# Locate the metric strip by its unique layout calculation, then remove only that BoxWithConstraints.
slot_marker = "val slots = ((maxWidth + 4.dp) / 64.dp).toInt()"
slot_at = s.find(slot_marker)
if slot_at < 0:
    raise SystemExit("Metric strip slot calculation not found")
metric_start = s.rfind("BoxWithConstraints(Modifier.fillMaxWidth().onGloballyPositioned {", 0, slot_at)
if metric_start < 0:
    raise SystemExit("Metric strip BoxWithConstraints start not found")
lead_grid_at = s.find("LeadGrid(activeLeadSet", slot_at)
if lead_grid_at < 0:
    raise SystemExit("Main LeadGrid call not found after metric strip")
metric_end = s.rfind("}", slot_at, lead_grid_at)
if metric_end < 0:
    raise SystemExit("Metric strip closing brace not found")
s = s[:metric_start] + s[metric_end + 1:]

# Restore the lead-set controls if the compact-layout patch omitted them; otherwise append cards.
if 'selected = leadDisplayMode == "standard"' not in s:
    lead_grid_at = s.find("LeadGrid(activeLeadSet")
    if lead_grid_at < 0:
        raise SystemExit("Main LeadGrid insertion point not found")
    row = """                        Row(
                            Modifier.fillMaxWidth()
                                .onGloballyPositioned {
                                    val location = IntArray(2)
                                    composeView.getLocationInWindow(location)
                                    screenshotTop = (it.positionInWindow().y - location[1]).roundToInt()
                                }
                                .horizontalScroll(rememberScrollState()),
                            horizontalArrangement = Arrangement.spacedBy(3.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            FilterChip(
                                selected = leadDisplayMode == "standard",
                                onClick = { leadDisplayMode = "standard" },
                                modifier = Modifier.height(if (compactLandscape) 21.dp else 28.dp),
                                label = { Text("12", fontSize = 9.sp) }
                            )
                            FilterChip(
                                selected = leadDisplayMode == "right",
                                onClick = { leadDisplayMode = "right" },
                                modifier = Modifier.height(if (compactLandscape) 21.dp else 28.dp),
                                label = { Text("Правые", fontSize = 9.sp) }
                            )
                            FilterChip(
                                selected = leadDisplayMode == "dorsal",
                                onClick = { leadDisplayMode = "dorsal" },
                                modifier = Modifier.height(if (compactLandscape) 21.dp else 28.dp),
                                label = { Text("Дорс.", fontSize = 9.sp) }
                            )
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
                        }
"""
    s = s[:lead_grid_at] + row + s[lead_grid_at:]
else:
    dorsal_at = s.find('selected = leadDisplayMode == "dorsal"')
    chip_end = s.find("\n                                )", dorsal_at)
    row_end = s.find("\n                            }", chip_end)
    if dorsal_at < 0 or chip_end < 0 or row_end < 0:
        raise SystemExit("Existing selector row boundaries not found")
    cards = """
                                orderedSelectedMetrics.forEach { metric ->
                                    MetricCard(metric.title, metric.value, metric.unit, Modifier.width(48.dp), metric.color)
                                }
                                MetricCard("⚙", "•••", "", Modifier.width(42.dp).clickable { metricPickerExpanded = true }, Color(0xFF72E8D0))"""
    s = s[:row_end] + cards + s[row_end:]

# Keep screenshot cropping aligned with the single combined row.
old = "Modifier.weight(1f).horizontalScroll(rememberScrollState()),"
new = """Modifier.weight(1f).horizontalScroll(rememberScrollState()).onGloballyPositioned {
                                    val location = IntArray(2)
                                    composeView.getLocationInWindow(location)
                                    screenshotTop = (it.positionInWindow().y - location[1]).roundToInt()
                                },"""
if s.count(old) != 1:
    raise SystemExit(f"Lead selector scroll modifier expected once, found {s.count(old)}")
s = s.replace(old, new, 1)

# Reduce the combined row height by approximately 25% in landscape.
s = s.replace("modifier = Modifier.height(28.dp),", "modifier = Modifier.height(if (compactLandscape) 21.dp else 28.dp),", 3)
s = s.replace(".padding(7.dp),\n                        verticalArrangement = Arrangement.spacedBy(5.dp)", ".padding(if (compactLandscape) 5.dp else 7.dp),\n                        verticalArrangement = Arrangement.spacedBy(if (compactLandscape) 3.dp else 5.dp)", 1)

c = canvas.read_text(encoding="utf-8")
c = c.replace(
    ".heightIn(min = if (LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE) 26.dp else 32.dp)",
    ".heightIn(min = if (LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE) 20.dp else 32.dp)",
    1
)
c = c.replace(".padding(horizontal = 5.dp, vertical = 3.dp)", ".padding(horizontal = 3.dp, vertical = 1.dp)", 1)
canvas.write_text(c, encoding="utf-8")
ui.write_text(s, encoding="utf-8")
print("Combined lead selectors and metric cards into one horizontally scrolling row; reduced landscape height by about 25%.")
