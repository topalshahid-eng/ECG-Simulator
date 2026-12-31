from pathlib import Path
import os

root = Path(os.environ.get("PROJECT_ROOT", ".")).resolve()
ui_path = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
gradle_path = root / "app/build.gradle.kts"
ui = ui_path.read_text(encoding="utf-8")


def block_span(source: str, marker: str) -> tuple[int, int]:
    start = source.find(marker)
    if start < 0:
        raise SystemExit(f"Could not find expected Kotlin block: {marker!r}")
    opening = source.find("{", start)
    depth = 0
    for pos in range(opening, len(source)):
        if source[pos] == "{":
            depth += 1
        elif source[pos] == "}":
            depth -= 1
            if depth == 0:
                return start, pos + 1
    raise SystemExit(f"Unbalanced Kotlin block: {marker!r}")


def remove_dialog_shell(block: str, call_marker: str) -> str:
    call_start = block.find(call_marker)
    if call_start < 0:
        raise SystemExit(f"Could not find expected Dialog call: {call_marker!r}")
    # Dialog's onDismiss lambda has its own braces; the outer content lambda is '}) {'.
    close_call = block.find("}) {", call_start)
    if close_call < 0:
        raise SystemExit("Could not locate Dialog content lambda")
    opening = close_call + 3
    depth = 0
    for pos in range(opening, len(block)):
        if block[pos] == "{":
            depth += 1
        elif block[pos] == "}":
            depth -= 1
            if depth == 0:
                return block[:call_start] + block[opening + 1:pos] + block[pos + 1:]
    raise SystemExit("Unbalanced Dialog content lambda")


# Move the original i-button content into the shared modal, after metricCatalogue.
start, end = block_span(ui, "    if (showPatternTeachingDialog) {")
old_info = ui[start:end]
if "findingTeachingInfo(" not in old_info or "PacingQuickControls(settings" not in old_info:
    raise SystemExit("Unexpected 1.1.201 information popup; refusing broad rewrite")
ui = ui[:start] + ui[end:]

# Convert the existing metric and parameter dialogs into sections of the shared dialog.
for old_marker, new_marker, dialog_marker in (
    (
        "                if (metricPickerExpanded) {",
        "                if (infoDialogSection == \"metrics\") {",
        "androidx.compose.ui.window.Dialog(onDismissRequest = { metricPickerExpanded = false }) {",
    ),
    (
        "                if (parametersExpanded) {",
        "                if (infoDialogSection == \"parameters\") {",
        "androidx.compose.ui.window.Dialog(onDismissRequest = { parametersExpanded = false }) {",
    ),
):
    start, end = block_span(ui, old_marker)
    section = ui[start:end].replace(old_marker, new_marker, 1)
    section = remove_dialog_shell(section, dialog_marker)
    ui = ui[:start] + section + ui[end:]

ui = ui.replace("    var metricPickerExpanded by rememberSaveable { mutableStateOf(false) }\n", "", 1)
state_line = "    var showPatternTeachingDialog by rememberSaveable { mutableStateOf(false) }\n"
if ui.count(state_line) != 1:
    raise SystemExit("Expected exactly one existing i-button dialog state")
ui = ui.replace(state_line, state_line + '    var infoDialogSection by rememberSaveable { mutableStateOf("overview") }\n', 1)

catalogue_anchor = "                val orderedSelectedMetrics = metricCatalogue.filter { it.id in selectedMetricIds }\n"
shared_dialog = """                val orderedSelectedMetrics = metricCatalogue.filter { it.id in selectedMetricIds }

                if (showPatternTeachingDialog) {
                    androidx.compose.ui.window.Dialog(onDismissRequest = { showPatternTeachingDialog = false }) {
                        Card(Modifier.fillMaxWidth(), shape = RoundedCornerShape(15.dp),
                            colors = CardDefaults.cardColors(containerColor = Color(0xFF12212C))) {
                            Column(Modifier.fillMaxWidth().heightIn(max = 560.dp)
                                .verticalScroll(rememberScrollState()).padding(12.dp),
                                verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.SpaceBetween) {
                                    Text("Информация и настройки", color = Color(0xFF72E8D0), fontSize = 14.sp, fontWeight = FontWeight.Bold)
                                    TextButton(onClick = { showPatternTeachingDialog = false }) { Text("✕", color = Color.White) }
                                }
                                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                                    listOf("overview" to "Информация", "parameters" to "Параметры", "metrics" to "Карточки").forEach { (section, label) ->
                                        FilterChip(selected = infoDialogSection == section, onClick = {
                                            infoDialogSection = section
                                            parametersExpanded = section == "parameters"
                                        }, label = { Text(label, fontSize = 11.sp) })
                                    }
                                }
                                if (infoDialogSection == "overview") {
                                    val teachingFinding = settings.effectiveMorphology().takeIf { it != "Без дополнительных изменений" }
                                        ?: settings.effectiveElectrolyte()
                                    val teachingInfo = findingTeachingInfo(teachingFinding, language)
                                    val pacingActive = isPacingScenario(settings)
                                    if (pacingActive) {
                                        Text("PACEMAKER CONTROLS", color = Color(0xFF72E8D0), fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                        PacingQuickControls(settings, onSettingsChange = { settings = it })
                                        Text("PACEMAKER STATUS", color = Color(0xFF72E8D0), fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                        PacingStatusStrip(settings, running, simulationTimeMs)
                                    }
                                    Text(tr("Типичные отведения", language) + ": " + teachingInfo.first, color = Color.White, fontSize = 13.sp)
                                    Text(tr("Что схематически показано", language) + ": " + teachingInfo.second, color = Color(0xFFD4E1E8), fontSize = 13.sp)
                                }
"""
if ui.count(catalogue_anchor) != 1:
    raise SystemExit("Could not uniquely locate metric catalogue insertion point")
ui = ui.replace(catalogue_anchor, shared_dialog, 1)

tv_anchor = "\n                if (tvMode) {"
if ui.count(tv_anchor) != 1:
    raise SystemExit("Could not uniquely locate TV section after modal sections")
ui = ui.replace(tv_anchor, """
                            }
                        }
                    }
                }

                if (tvMode) {""", 1)

# All three existing entry points now open the same modal, selecting the relevant tab.
replacements = (
    ("onSettings = { parametersExpanded = !parametersExpanded },",
     'onSettings = { infoDialogSection = "parameters"; parametersExpanded = true; showPatternTeachingDialog = true },'),
    ("Modifier.width(42.dp).clickable { metricPickerExpanded = true },",
     'Modifier.width(42.dp).clickable { infoDialogSection = "metrics"; showPatternTeachingDialog = true },'),
    (".clickable { showPatternTeachingDialog = true },",
     '.clickable { infoDialogSection = "overview"; showPatternTeachingDialog = true },'),
)
for old, new in replacements:
    if ui.count(old) != 1:
        raise SystemExit(f"Expected exactly one trigger: {old}")
    ui = ui.replace(old, new, 1)
ui = ui.replace("metricPickerExpanded = false", "showPatternTeachingDialog = false")
ui = ui.replace("parametersExpanded = false", "showPatternTeachingDialog = false")

# The shared dialog owns scrolling; avoid nested scroll containers inside sections.
ui = ui.replace(
    "Column(Modifier.fillMaxWidth().heightIn(max = 520.dp).verticalScroll(rememberScrollState()).padding(12.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {",
    "Column(Modifier.fillMaxWidth().padding(12.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {",
    1,
)
ui = ui.replace(
    "Modifier.fillMaxWidth().heightIn(max = 560.dp)\n            .verticalScroll(rememberScrollState()).padding(9.dp),",
    "Modifier.fillMaxWidth().padding(9.dp),",
    1,
)

ui_path.write_text(ui, encoding="utf-8")

gradle = gradle_path.read_text(encoding="utf-8")
if 'versionCode = 311' not in gradle or 'versionName = "1.1.201"' not in gradle:
    raise SystemExit("Expected source baseline 1.1.201 (311); refusing version overwrite")
gradle = gradle.replace("versionCode = 311", "versionCode = 312", 1)
gradle = gradle.replace('versionName = "1.1.201"', 'versionName = "1.1.202"', 1)
gradle_path.write_text(gradle, encoding="utf-8")
print("Unified info, parameters and metric-card controls in the existing i-button dialog; version 1.1.202 (312).")
