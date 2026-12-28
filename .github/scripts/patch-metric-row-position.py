from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
ui = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
canvas = root / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
s = ui.read_text(encoding="utf-8")

# Remove any legacy standalone metric strip.
metric_start = "                BoxWithConstraints(Modifier.fillMaxWidth().onGloballyPositioned {"
start = s.rfind(metric_start)
if start >= 0:
    lead_grid = "                        LeadGrid(activeLeadSet"
    end = s.find(lead_grid, start)
    if end < 0:
        raise SystemExit("LeadGrid boundary after old metric strip not found")
    s = s[:start] + s[end:]

# Restore the lead-set selector and place all selected metrics beside it in ONE row.
if 'selected = leadDisplayMode == "standard"' not in s:
    lead_grid = "                        LeadGrid(activeLeadSet"
    at = s.find(lead_grid)
    if at < 0:
        raise SystemExit("Main 12-lead grid insertion point not found")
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
    s = s[:at] + row + s[at:]

# Tighten the surrounding monitor spacing by 25% in landscape.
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
print("Restored 12/Right/Dorsal selectors and placed selected metrics beside them in one compact horizontal row.")
