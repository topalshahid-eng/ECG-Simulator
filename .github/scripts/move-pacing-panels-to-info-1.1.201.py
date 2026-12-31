from pathlib import Path
import os

root = Path(os.environ.get("PROJECT_ROOT", ".")).resolve()
ui_path = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
gradle_path = root / "app/build.gradle.kts"
ui = ui_path.read_text(encoding="utf-8")

inline_pacing = '''                if (isPacingScenario(settings)) {
                    PacingQuickControls(settings, onSettingsChange = { settings = it })
                    PacingStatusStrip(settings, running, simulationTimeMs)
                }
'''
if ui.count(inline_pacing) != 1:
    raise SystemExit(f"Expected exactly one inline pacing panel block; found {ui.count(inline_pacing)}")
ui = ui.replace(inline_pacing, "", 1)

start_marker = "    if (showPatternTeachingDialog) {\n"
end_marker = "var showStartupWarning by rememberSaveable { mutableStateOf(true) }"
start = ui.find(start_marker)
end = ui.find(end_marker, start + len(start_marker))
if start < 0 or end < 0:
    raise SystemExit("Could not locate the existing info-button teaching dialog block")
old_block = ui[start:end]
if "findingTeachingInfo(" not in old_block or "Учебное пояснение шаблона" not in old_block:
    raise SystemExit("Existing teaching dialog does not match expected baseline")

new_block = '''    if (showPatternTeachingDialog) {
        val teachingFinding = settings.effectiveMorphology().takeIf { it != "Без дополнительных изменений" }
            ?: settings.effectiveElectrolyte()
        val teachingInfo = findingTeachingInfo(teachingFinding, language)
        val pacingActive = isPacingScenario(settings)
        androidx.compose.ui.window.Dialog(onDismissRequest = { showPatternTeachingDialog = false }) {
            Card(
                Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(15.dp),
                colors = CardDefaults.cardColors(containerColor = Color(0xFF12212C))
            ) {
                Column(
                    Modifier.fillMaxWidth().heightIn(max = 560.dp)
                        .verticalScroll(rememberScrollState()).padding(14.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Row(
                        Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Text(
                            tr(if (pacingActive) "Стимулятор — управление и информация" else "Учебное пояснение шаблона", language),
                            color = Color(0xFF72E8D0),
                            fontWeight = FontWeight.Bold,
                            fontSize = 14.sp
                        )
                        TextButton(onClick = { showPatternTeachingDialog = false }) {
                            Text("✕", color = Color.White)
                        }
                    }
                    if (pacingActive) {
                        Text("PACEMAKER CONTROLS", color = Color(0xFF72E8D0), fontSize = 11.sp, fontWeight = FontWeight.Bold)
                        PacingQuickControls(settings, onSettingsChange = { settings = it })
                        Text("PACEMAKER STATUS", color = Color(0xFF72E8D0), fontSize = 11.sp, fontWeight = FontWeight.Bold)
                        PacingStatusStrip(settings, running, simulationTimeMs)
                    }
                    Text(tr("Типичные отведения", language) + ": " + teachingInfo.first, color = Color.White, fontSize = 13.sp)
                    Text(tr("Что схематически показано", language) + ": " + teachingInfo.second, color = Color(0xFFD4E1E8), fontSize = 13.sp)
                    TextButton(
                        onClick = { showPatternTeachingDialog = false },
                        modifier = Modifier.align(Alignment.End)
                    ) { Text(tr("Закрыть", language)) }
                }
            }
        }
    }
'''
ui = ui[:start] + new_block + ui[end:]

if ui.count(".clickable { showPatternTeachingDialog = true }") != 1:
    raise SystemExit("Expected the existing single info button trigger to remain intact")
if "PacingQuickControls(settings" not in ui or "PacingStatusStrip(settings" not in ui:
    raise SystemExit("Pacing controls were not moved into the information popup")
if "PacingQuickControls(settings" in ui[ui.find("val displayedRate"):ui.find("val asystole")]:
    raise SystemExit("Pacing controls still appear in the main monitor layout")

ui_path.write_text(ui, encoding="utf-8")
gradle = gradle_path.read_text(encoding="utf-8")
if 'versionCode = 310' not in gradle or 'versionName = "1.1.200"' not in gradle:
    raise SystemExit("Unexpected app version; refusing to patch")
gradle = gradle.replace('versionCode = 310', 'versionCode = 311', 1)
gradle = gradle.replace('versionName = "1.1.200"', 'versionName = "1.1.201"', 1)
gradle_path.write_text(gradle, encoding="utf-8")
print("Moved pacing controls and status into existing i-button popup; version 1.1.201 (311).")