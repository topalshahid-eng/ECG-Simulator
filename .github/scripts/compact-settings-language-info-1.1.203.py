from pathlib import Path
import os
root = Path(os.environ.get("PROJECT_ROOT", ".")).resolve()
ui_path = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
top_path = root / "app/src/main/java/com/example/ecgsimulator/EcgMonitorTopBar.kt"
loc_path = root / "app/src/main/java/com/example/ecgsimulator/EcgLocalization.kt"
gradle_path = root / "app/build.gradle.kts"
ui = ui_path.read_text(encoding="utf-8")
top = top_path.read_text(encoding="utf-8")
start = ui.index("                MonitorTopBar(\n")
expr_start = ui.index("                    scenarioSummary = ", start)
expr_end = ui.index("                    running = running,", expr_start)
expr = ui[expr_start + len("                    scenarioSummary = "):expr_end].rstrip().removesuffix(",")
if "Текущая комбинация:" not in expr or "selectedScenarioOptionIdsByGroup()" not in expr:
    raise SystemExit("Unexpected scenario summary expression; refusing patch")
expr = expr.replace('"Текущая комбинация: "', 'scenarioText("Текущая комбинация", language) + ": "')
replacement = "                val scenarioSummary = " + expr + "\n                MonitorTopBar(\n                    language = language,\n"
ui = ui[:start] + replacement + ui[expr_end:]
old = '                    onSettings = { infoDialogSection = "parameters"; parametersExpanded = true; showPatternTeachingDialog = true },\n'
if ui.count(old) != 1:
    raise SystemExit("Expected exactly one gear settings callback")
ui = ui.replace(old, "", 1)
anchor = """                                    val pacingActive = isPacingScenario(settings)
                                    if (pacingActive) {"""
if ui.count(anchor) != 1:
    raise SystemExit("Could not locate information section")
ui = ui.replace(anchor, """                                    val pacingActive = isPacingScenario(settings)
                                    Text(scenarioSummary, color = Color(0xFFD4E1E8), fontSize = 12.sp)
                                    if (pacingActive) {""", 1)
old = """                                MetricCard(
                                    if (orderedSelectedMetrics.size > 5) "Ещё" else "⚙",
                                    if (orderedSelectedMetrics.size > 5) "+${orderedSelectedMetrics.size - 5}" else "•••",
                                    "",
                                    Modifier.width(42.dp).clickable { infoDialogSection = "metrics"; showPatternTeachingDialog = true },
                                    Color(0xFF72E8D0)
                                )"""
new = """                                MetricCard(
                                    "⚙",
                                    "•••",
                                    "",
                                    Modifier.width(42.dp).clickable { infoDialogSection = "metrics"; showPatternTeachingDialog = true },
                                    Color(0xFF72E8D0)
                                )"""
if ui.count(old) != 1:
    raise SystemExit("Expected exactly one trailing metric card")
ui = ui.replace(old, new, 1)
ui = ui.replace("Порядок карточек сохраняется; лишние помещаются за кнопкой «Ещё».", "Порядок карточек сохраняется.", 1)
ui_path.write_text(ui, encoding="utf-8")
if "    scenarioSummary: String,\n" not in top or "    onSettings: () -> Unit,\n" not in top:
    raise SystemExit("Unexpected top bar API")
top = top.replace("    scenarioSummary: String,\n", "", 1)
top = top.replace("    onSettings: () -> Unit,\n", "", 1)
old = """        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(1.dp)) {
            Text("ECG Simulator", color = Color(0xFFF1F7FC), fontSize = 13.sp, fontWeight = FontWeight.Bold, maxLines = 1)
            Text(scenarioSummary, color = Color(0xFF9DB4C4), fontSize = 9.sp, fontWeight = FontWeight.SemiBold, maxLines = 2)
        }"""
new = """        Text("ECG Simulator", Modifier.weight(1f), color = Color(0xFFF1F7FC), fontSize = 13.sp, fontWeight = FontWeight.Bold, maxLines = 1)"""
if top.count(old) != 1:
    raise SystemExit("Could not locate scenario summary in top bar")
top = top.replace(old, new, 1)
old = """        Box {
            var gearMenu by remember { mutableStateOf(false) }
            FilledTonalButton(onClick = { gearMenu = true }, modifier = Modifier.size(width = 34.dp, height = 34.dp), contentPadding = PaddingValues(0.dp), colors = ButtonDefaults.filledTonalButtonColors(containerColor = Color(0xFF344657), contentColor = Color.White), shape = RoundedCornerShape(50)) {
                Text("⚙", fontSize = 17.sp)
            }
            DropdownMenu(expanded = gearMenu, onDismissRequest = { gearMenu = false }) {
                DropdownMenuItem(text = { Text(tr("Параметры", language), fontWeight = FontWeight.SemiBold) }, onClick = { onSettings(); gearMenu = false })
                Divider()
                listOf("Русский", "English", "Azərbaycan dili", "ქართული").forEach { item ->
                    DropdownMenuItem(text = { Text((if (language == item) "✓ " else "") + item) }, onClick = { onLanguage(item); gearMenu = false })
                }
            }
        }"""
new = """        Box {
            var gearMenu by remember { mutableStateOf(false) }
            var languagesExpanded by remember { mutableStateOf(false) }
            FilledTonalButton(onClick = { gearMenu = true; languagesExpanded = false }, modifier = Modifier.size(width = 34.dp, height = 34.dp), contentPadding = PaddingValues(0.dp), colors = ButtonDefaults.filledTonalButtonColors(containerColor = Color(0xFF344657), contentColor = Color.White), shape = RoundedCornerShape(50)) {
                Text("⚙", fontSize = 17.sp)
            }
            DropdownMenu(expanded = gearMenu, onDismissRequest = { gearMenu = false; languagesExpanded = false }) {
                DropdownMenuItem(
                    text = { Text(tr("Языки", language), fontWeight = FontWeight.SemiBold) },
                    trailingIcon = { Text(if (languagesExpanded) "▾" else "▸", color = Color.White) },
                    onClick = { languagesExpanded = !languagesExpanded }
                )
                if (languagesExpanded) {
                    listOf("Русский", "English", "Azərbaycan dili", "ქართული").forEach { item ->
                        DropdownMenuItem(
                            text = { Text((if (language == item) "✓ " else "") + item) },
                            onClick = { onLanguage(item); gearMenu = false; languagesExpanded = false }
                        )
                    }
                }
            }
        }"""
if top.count(old) != 1:
    raise SystemExit("Could not locate original gear dropdown")
top = top.replace(old, new, 1)
top_path.write_text(top, encoding="utf-8")
loc = loc_path.read_text(encoding="utf-8")
for old, new in (
    ('"Язык" to "Language",', '"Язык" to "Language", "Языки" to "Languages",'),
    ('"Язык" to "Dil",', '"Язык" to "Dil", "Языки" to "Dillər",'),
    ('"Язык" to "ენა",', '"Язык" to "ენა", "Языки" to "ენები",'),
):
    if loc.count(old) != 1:
        raise SystemExit(f"Missing unique localization anchor: {old}")
    loc = loc.replace(old, new, 1)
loc_path.write_text(loc, encoding="utf-8")
ui = ui_path.read_text(encoding="utf-8")
ui = ui.replace("                    scenarioSummary = scenarioSummary,\n", "", 1)
ui_path.write_text(ui, encoding="utf-8")
gradle = gradle_path.read_text(encoding="utf-8")
if 'versionCode = 312' not in gradle or 'versionName = "1.1.202"' not in gradle:
    raise SystemExit("Unexpected source version; refusing version bump")
gradle = gradle.replace("versionCode = 312", "versionCode = 313", 1)
gradle = gradle.replace('versionName = "1.1.202"', 'versionName = "1.1.203"', 1)
gradle_path.write_text(gradle, encoding="utf-8")
print("Applied focused 1.1.203 UI changes.")
