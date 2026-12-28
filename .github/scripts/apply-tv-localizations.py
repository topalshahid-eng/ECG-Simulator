from pathlib import Path
import os
import re

root = Path(os.environ["PROJECT_ROOT"])
ui_path = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
tv_path = root / "app/src/main/java/com/example/ecgsimulator/TvDisplayController.kt"

def replace_once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one match, found {count}")
    return text.replace(old, new, 1)

# Add the localization definitions as a normal Kotlin source file.
localizations = r'''package com.example.ecgsimulator

internal data class TvLeadLocalization(
    val id: String,
    val title: String,
    val group: String,
    val leads: List<String>
)

internal val TV_LEAD_LOCALIZATIONS = listOf(
    TvLeadLocalization("anteroseptal", "Переднеперегородочный", "Передняя и боковая группы", listOf("V1", "V2", "II", "III", "aVF", "V6")),
    TvLeadLocalization("anterior", "Передний", "Передняя и боковая группы", listOf("V2", "V3", "V4", "II", "III", "aVF")),
    TvLeadLocalization("apical", "Верхушечный", "Передняя и боковая группы", listOf("V3", "V4", "V5", "I", "aVR", "aVL")),
    TvLeadLocalization("anterolateral", "Переднебоковой", "Передняя и боковая группы", listOf("V3", "V4", "V5", "V6", "III", "aVF")),
    TvLeadLocalization("high_lateral", "Высокий боковой", "Передняя и боковая группы", listOf("I", "aVL", "II", "III", "aVF", "V2")),
    TvLeadLocalization("lateral", "Боковой", "Передняя и боковая группы", listOf("I", "aVL", "V5", "V6", "III", "aVF")),
    TvLeadLocalization("extensive_anterior", "Распространенный передний", "Передняя и боковая группы", listOf("V1", "V2", "V3", "V4", "aVL", "III")),
    TvLeadLocalization("left_main", "Ствол ЛКА", "Передняя и боковая группы", listOf("aVR", "V1", "V4", "V5", "II", "aVF")),
    TvLeadLocalization("inferior", "Нижний", "Нижняя и задняя группы", listOf("II", "III", "aVF", "I", "aVL", "V2")),
    TvLeadLocalization("posterior", "Задний", "Нижняя и задняя группы", listOf("V7", "V8", "V9", "V1", "V2", "V3")),
    TvLeadLocalization("inferolateral", "Нижнебоковой", "Нижняя и задняя группы", listOf("II", "III", "aVF", "V5", "V6", "aVL")),
    TvLeadLocalization("posteroinferior", "Задненижний", "Нижняя и задняя группы", listOf("II", "III", "aVF", "V7", "V8", "V2")),
    TvLeadLocalization("posterolateral", "Заднебоковой", "Нижняя и задняя группы", listOf("V5", "V6", "V7", "V8", "V9", "V2")),
    TvLeadLocalization("posteroinferolateral", "Задненижнебоковой", "Нижняя и задняя группы", listOf("II", "III", "aVF", "V6", "V8", "V2")),
    TvLeadLocalization("inferior_rv", "Нижний + правого желудочка", "Правый желудочек", listOf("V3R", "V4R", "V5R", "III", "aVF", "aVL")),
    TvLeadLocalization("isolated_rv", "Изолированный правый желудочек", "Правый желудочек", listOf("V3R", "V4R", "V5R", "V6R", "V1", "aVL"))
)
'''
(root / "app/src/main/java/com/example/ecgsimulator/TvLeadLocalizations.kt").write_text(localizations, encoding="utf-8")

# UI state, persistence, and TV controller update.
ui = ui_path.read_text(encoding="utf-8")
old_state = '''    var tvShowAllLeads by rememberSaveable {
        mutableStateOf(preferences.getBoolean("ui_tv_show_all_leads", true))
    }
    LaunchedEffect(tvSelectedLead) { preferences.edit().putString("ui_tv_selected_lead", tvSelectedLead).apply() }
    LaunchedEffect(tvShowAllLeads) { preferences.edit().putBoolean("ui_tv_show_all_leads", tvShowAllLeads).apply() }'''
new_state = '''    var tvShowAllLeads by rememberSaveable {
        mutableStateOf(preferences.getBoolean("ui_tv_show_all_leads", true))
    }
    var tvSelectedLocalizationId by rememberSaveable {
        mutableStateOf(preferences.getString("ui_tv_localization_id", "") ?: "")
    }
    val tvSelectedLocalizationLeads = TV_LEAD_LOCALIZATIONS.firstOrNull { it.id == tvSelectedLocalizationId }?.leads.orEmpty()
    LaunchedEffect(tvSelectedLead) { preferences.edit().putString("ui_tv_selected_lead", tvSelectedLead).apply() }
    LaunchedEffect(tvShowAllLeads) { preferences.edit().putBoolean("ui_tv_show_all_leads", tvShowAllLeads).apply() }
    LaunchedEffect(tvSelectedLocalizationId) { preferences.edit().putString("ui_tv_localization_id", tvSelectedLocalizationId).apply() }'''
ui = replace_once(ui, old_state, new_state, "TV state block")

old_update = '''            tvSelectedLead,
            tvShowAllLeads
        )'''
new_update = '''            tvSelectedLead,
            tvShowAllLeads,
            tvSelectedLocalizationLeads
        )'''
ui = replace_once(ui, old_update, new_update, "TV controller update call")

# Replace the TV selection UI with existing lead controls plus grouped six-lead localizations.
start_marker = '                if (tvMode) {\n                    Text(tr("Выбор отведения для телевизора", language)'
start = ui.find(start_marker)
if start < 0:
    raise SystemExit("TV picker start marker not found")
else_marker = '                } else {\n                    Column(\n                        Modifier.fillMaxWidth()'
end = ui.find(else_marker, start)
if end < 0:
    raise SystemExit("TV picker end marker not found")
tv_ui = '''                if (tvMode) {
                    Text(tr("Выбор отведений в телевизоре", language), color = Color.White, fontWeight = FontWeight.SemiBold)
                    Text(
                        tr(if (tvDisplayController.connected) "Телевизор подключён — изображение выводится отдельно" else "Телевизор не обнаружен. Подключите его через Wi-Fi / Smart View", language),
                        color = if (tvDisplayController.connected) Color(0xFF55E6C1) else Color(0xFFFFC66D),
                        fontSize = 12.sp
                    )
                    Row(
                        Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                        horizontalArrangement = Arrangement.spacedBy(5.dp)
                    ) {
                        FilterChip(
                            selected = tvShowAllLeads && tvSelectedLocalizationId.isBlank(),
                            onClick = {
                                tvSelectedLocalizationId = ""
                                tvShowAllLeads = true
                            },
                            label = { Text("12") }
                        )
                        allLeads.distinct().forEach { lead ->
                            FilterChip(
                                selected = !tvShowAllLeads && tvSelectedLocalizationId.isBlank() && tvSelectedLead == lead,
                                onClick = {
                                    tvSelectedLead = lead
                                    tvSelectedLocalizationId = ""
                                    tvShowAllLeads = false
                                },
                                label = { Text(lead) }
                            )
                        }
                    }
                    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        listOf("Передняя и боковая группы", "Нижняя и задняя группы", "Правый желудочек").forEach { group ->
                            Text(group, color = Color(0xFF9CC7D9), fontSize = 11.sp, fontWeight = FontWeight.SemiBold)
                            Row(
                                Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                                horizontalArrangement = Arrangement.spacedBy(5.dp)
                            ) {
                                TV_LEAD_LOCALIZATIONS.filter { it.group == group }.forEach { localization ->
                                    FilterChip(
                                        selected = tvSelectedLocalizationId == localization.id,
                                        onClick = {
                                            tvSelectedLocalizationId = localization.id
                                            tvShowAllLeads = false
                                        },
                                        modifier = Modifier.height(30.dp),
                                        label = { Text(localization.title, fontSize = 10.sp) }
                                    )
                                }
                            }
                        }
                    }'''
ui = ui[:start] + tv_ui + ui[end:]
# On the phone, keep the extra-lead picker but remove its separate preview trace.
old_extra_block = '''                    Text("${tr("Выбранное отведение", language)}: $selectedLead", color = Color.LightGray, fontSize = 12.sp)
                    Box(Modifier.fillMaxWidth().pointerInput(selectedLead) {
                        detectTapGestures(onDoubleTap = { expandedLead = selectedLead })
                    }) {
                        ResponsiveEcgTrace(settings, selectedLead, running, displayStyle, traceSimulationTimeMs, language, expanded = false, simulationTimeFractionMs = traceSimulationTimeFractionMs)
                    }
                    Text(tr("Дополнительные отведения", language), color = Color.White, fontWeight = FontWeight.SemiBold)
                    Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                        extraLeads.forEach { lead ->
                            FilterChip(selected = selectedLead == lead, onClick = { selectedLead = lead }, modifier = Modifier.height(29.dp), label = { Text(lead, fontSize = 10.sp) })
                        }
                    }'''
new_extra_block = '''                    Text(tr("Дополнительные отведения", language), color = Color.White, fontWeight = FontWeight.SemiBold)
                    Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                        extraLeads.forEach { lead ->
                            FilterChip(
                                selected = selectedLead == lead,
                                onClick = {
                                    selectedLead = lead
                                    expandedLead = lead
                                },
                                modifier = Modifier.height(29.dp),
                                label = { Text(lead, fontSize = 10.sp) }
                            )
                        }
                    }'''
ui = replace_once(ui, old_extra_block, new_extra_block, "phone extra-lead preview removal and fullscreen selection")

# Add three phone-side lead-layout modes while preserving the same LeadGrid
# renderer and its existing double-tap-to-fullscreen behavior.
old_mode_state = '''    var expandedLead by rememberSaveable { mutableStateOf<String?>(null) }'''
new_mode_state = '''    var expandedLead by rememberSaveable { mutableStateOf<String?>(null) }
    var leadDisplayMode by rememberSaveable { mutableStateOf("standard") }
    val activeLeadSet = when (leadDisplayMode) {
        "right" -> listOf("I", "II", "III", "aVR", "aVL", "aVF", "V1", "V2", "V3R", "V4R", "V5R", "V6R")
        "dorsal" -> listOf("II", "III", "aVF", "V1", "V2", "V3", "V6", "V7", "V8", "V9", "V3R", "V4R")
        else -> standardLeads
    }'''
ui = replace_once(ui, old_mode_state, new_mode_state, "phone lead layout state")

old_heading = '''                            Text("ECG WAVEFORMS", color = Color(0xFFEAF6FF), fontSize = 11.sp, fontWeight = FontWeight.Bold)'''
new_heading = '''                            Row(
                                Modifier.weight(1f).horizontalScroll(rememberScrollState()),
                                horizontalArrangement = Arrangement.spacedBy(3.dp),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                FilterChip(
                                    selected = leadDisplayMode == "standard",
                                    onClick = { leadDisplayMode = "standard" },
                                    modifier = Modifier.height(28.dp),
                                    label = { Text("12", fontSize = 9.sp) }
                                )
                                FilterChip(
                                    selected = leadDisplayMode == "right",
                                    onClick = { leadDisplayMode = "right" },
                                    modifier = Modifier.height(28.dp),
                                    label = { Text("Правые", fontSize = 9.sp) }
                                )
                                FilterChip(
                                    selected = leadDisplayMode == "dorsal",
                                    onClick = { leadDisplayMode = "dorsal" },
                                    modifier = Modifier.height(28.dp),
                                    label = { Text("Дорс.", fontSize = 9.sp) }
                                )
                            }'''
ui = replace_once(ui, old_heading, new_heading, "replace ECG WAVEFORMS heading with layout buttons")
ui = replace_once(
    ui,
    '''                    LeadGrid(standardLeads, settings, running, displayStyle, traceSimulationTimeMs, language, traceSimulationTimeFractionMs, onLeadDoubleTap = { expandedLead = it })''',
    '''                    LeadGrid(activeLeadSet, settings, running, displayStyle, traceSimulationTimeMs, language, traceSimulationTimeFractionMs, onLeadDoubleTap = { expandedLead = it })''',
    "phone lead grid uses selected layout"
)
ui_path.write_text(ui, encoding="utf-8")

# Extend the secondary display controller to carry and render six selected leads.
tv = tv_path.read_text(encoding="utf-8")
if "import androidx.compose.ui.Alignment" not in tv:
    tv = tv.replace("import androidx.compose.ui.Modifier\n", "import androidx.compose.ui.Modifier\nimport androidx.compose.ui.Alignment\n", 1)
tv = replace_once(tv,
    '''    var showAllLeads by mutableStateOf(true)
        private set
    var connected''',
    '''    var showAllLeads by mutableStateOf(true)
        private set
    var selectedLeads by mutableStateOf<List<String>>(emptyList())
        private set
    var connected''',
    "controller selectedLeads state")
tv = replace_once(tv,
    '''    fun update(isEnabled: Boolean, nextContent: TvDisplayContent, nextLead: String, showAll: Boolean) {
        enabled = isEnabled
        content = nextContent
        selectedLead = nextLead
        showAllLeads = showAll
        refreshPresentation()
    }''',
    '''    fun update(isEnabled: Boolean, nextContent: TvDisplayContent, nextLead: String, showAll: Boolean, nextLeads: List<String> = emptyList()) {
        enabled = isEnabled
        content = nextContent
        selectedLead = nextLead
        showAllLeads = showAll
        selectedLeads = nextLeads
        refreshPresentation()
    }''',
    "controller update signature")
tv = replace_once(tv,
    '''                val showAll = controller.showAllLeads
                MaterialTheme''',
    '''                val showAll = controller.showAllLeads
                val leads = controller.selectedLeads
                MaterialTheme''',
    "presentation selected leads")
tv = replace_once(tv,
    '''if (current != null) TvMonitorScreen(current, lead, showAll)''',
    '''if (current != null) TvMonitorScreen(current, lead, showAll, leads)''',
    "TV screen call")
tv = replace_once(tv,
    '''private fun TvMonitorScreen(content: TvDisplayContent, selectedLead: String, showAllLeads: Boolean) {
    val background = if (content.style == DisplayStyle.MONITOR) Color(0xFF101713) else paperBg
    if (!showAllLeads) {''',
    '''private fun TvMonitorScreen(content: TvDisplayContent, selectedLead: String, showAllLeads: Boolean, selectedLeads: List<String>) {
    val background = if (content.style == DisplayStyle.MONITOR) Color(0xFF101713) else paperBg
    if (selectedLeads.size == 6) {
        Column(
            Modifier.fillMaxSize().background(background).padding(6.dp),
            verticalArrangement = Arrangement.spacedBy(3.dp)
        ) {
            selectedLeads.forEach { lead ->
                Row(
                    Modifier.fillMaxWidth().weight(1f),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(
                        lead,
                        modifier = Modifier.width(44.dp),
                        color = if (content.style == DisplayStyle.MONITOR) Color(0xFF8EEBAA) else Color(0xFF7D202B),
                        fontSize = 13.sp,
                        fontWeight = FontWeight.Bold
                    )
                    EcgTrace(
                        Modifier.weight(1f).fillMaxHeight(), content.settings, lead, content.running, content.style,
                        content.simulationTimeMs, content.language, content.simulationTimeFractionMs
                    )
                }
            }
        }
    } else if (!showAllLeads) {''',
    "six-lead TV screen renderer")
tv_path.write_text(tv, encoding="utf-8")

print("Applied 16 TV localization presets and six-trace TV renderer.")
