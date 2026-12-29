from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
tv = root / "app/src/main/java/com/example/ecgsimulator/TvDisplayController.kt"
s = tv.read_text()
old = '''    Box(Modifier.fillMaxSize().background(background).padding(6.dp)) {
        LeadGrid(
            selectedLeads.takeIf { it.size == 12 } ?: standardLeads,
            content.settings, content.running, content.style,
            content.simulationTimeMs, content.language, content.simulationTimeFractionMs
        )
    }
'''
new = '''    TvFullScreenLeadGrid(
        selectedLeads.takeIf { it.size == 12 } ?: standardLeads,
        content
    )
'''
assert old in s
s = s.replace(old, new, 1)
s += '''

@Composable
private fun TvFullScreenLeadGrid(leads: List<String>, content: TvDisplayContent) {
    val background = if (content.style == DisplayStyle.MONITOR) Color(0xFF101713) else paperBg
    BoxWithConstraints(
        Modifier.fillMaxSize().background(background).padding(4.dp)
    ) {
        val rows = leads.chunked(4)
        Column(Modifier.fillMaxSize(), verticalArrangement = Arrangement.spacedBy(3.dp)) {
            rows.forEach { rowLeads ->
                Row(
                    Modifier.fillMaxWidth().weight(1f),
                    horizontalArrangement = Arrangement.spacedBy(4.dp)
                ) {
                    rowLeads.forEach { lead ->
                        Column(
                            Modifier.weight(1f).fillMaxHeight()
                                .background(if (content.style == DisplayStyle.MONITOR) Color(0xFF10202A) else Color(0xFFF9F7F0))
                                .padding(horizontal = 3.dp, vertical = 2.dp)
                        ) {
                            Text(
                                lead,
                                color = if (content.style == DisplayStyle.MONITOR) Color(0xFF8EEBAA) else Color(0xFF7D202B),
                                fontSize = 12.sp,
                                fontWeight = FontWeight.Bold
                            )
                            EcgTrace(
                                Modifier.fillMaxWidth().weight(1f),
                                content.settings,
                                lead,
                                content.running,
                                content.style,
                                content.simulationTimeMs,
                                content.language,
                                content.simulationTimeFractionMs
                            )
                        }
                    }
                    repeat(4 - rowLeads.size) { Spacer(Modifier.weight(1f)) }
                }
            }
        }
    }
}
'''
tv.write_text(s)

ui = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
s = ui.read_text()
needle = '''                    Text(
                        tr(if (tvDisplayController.connected) "Телевизор подключён — изображение выводится отдельно" else "Телевизор не обнаружен. Подключите его через Wi-Fi / Smart View", language),
                        color = if (tvDisplayController.connected) Color(0xFF55E6C1) else Color(0xFFFFC66D),
                        fontSize = 12.sp
                    )
'''
insert = needle + '''                    Row(
                        Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(6.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        val tvNextSpeed = if (settings.speed == 25) 50 else 25
                        val tvNextGain = when (settings.gain) {
                            5f -> 10f
                            10f -> 20f
                            20f -> 5f
                            else -> 10f
                        }
                        FilterChip(
                            selected = settings.speed == 25,
                            onClick = { settings = settings.copy(speed = tvNextSpeed) },
                            modifier = Modifier.height(30.dp),
                            label = { Text("${settings.speed} mm/s", fontSize = 11.sp) }
                        )
                        FilterChip(
                            selected = settings.gain == 10f,
                            onClick = { settings = settings.copy(gain = tvNextGain) },
                            modifier = Modifier.height(30.dp),
                            label = { Text("${settings.gain.toInt()} mm/mV", fontSize = 11.sp) }
                        )
                    }
'''
assert needle in s
s = s.replace(needle, insert, 1)
ui.write_text(s)
print("Expanded standard/right/dorsal TV layouts to full-screen and restored phone TV calibration controls")
