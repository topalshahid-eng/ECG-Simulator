from pathlib import Path

ROOT = Path("source-project/app/src/main/java/com/example/ecgsimulator")
ui = ROOT / "EcgUi.kt"
source = ui.read_text()

def block_end(text, opening):
    depth = 0
    quote = False
    triple = False
    escaped = False
    line_comment = False
    block_comment = False
    i = opening
    while i < len(text):
        ch = text[i]
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if line_comment:
            if ch == "\n": line_comment = False
        elif block_comment:
            if ch == "*" and nxt == "/":
                block_comment = False
                i += 1
        elif triple:
            if text.startswith('"""', i):
                triple = False
                i += 2
        elif quote:
            if escaped: escaped = False
            elif ch == "\\\\": escaped = True
            elif ch == '"': quote = False
        elif text.startswith('"""', i):
            triple = True
            i += 2
        elif ch == "/" and nxt == "/":
            line_comment = True
            i += 1
        elif ch == "/" and nxt == "*":
            block_comment = True
            i += 1
        elif ch == '"':
            quote = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0: return i
        i += 1
    raise SystemExit("Unbalanced Kotlin block")

def extract_if(marker, replacement):
    global source
    start = source.index(marker)
    opening = source.index("{", start)
    end = block_end(source, opening)
    block = source[start:end + 1]
    source = source[:start] + replacement + source[end + 1:]
    return block

# Move the TV connection dialog into a focused UI component.
tv_block = extract_if("    if (showTvConnectionDialog) {", """    EcgTvConnectionDialog(
        visible = showTvConnectionDialog,
        language = language,
        connected = tvDisplayController.connected,
        onDismiss = { showTvConnectionDialog = false },
        onOpenCastSettings = {
            showTvConnectionDialog = false
            runCatching {
                context.startActivity(android.content.Intent(android.provider.Settings.ACTION_CAST_SETTINGS))
            }.onFailure {
                runCatching { context.startActivity(android.content.Intent(android.provider.Settings.ACTION_WIFI_SETTINGS)) }
            }
        }
    )""")
tv_body = tv_block[tv_block.index("{") + 1:-1]
tv_body = tv_body.replace("tvDisplayController.connected", "connected")
# Keep only the AlertDialog expression; indentation is cosmetic.
tv_body = tv_body.replace("showTvConnectionDialog = false", "onDismiss()")
# Replace nested startActivity handler with supplied callback.
old_handler_start = tv_body.index("        confirmButton = {")
old_handler_end = tv_body.index("        dismissButton = {", old_handler_start)
tv_body = tv_body[:old_handler_start] + """        confirmButton = {
            TextButton(onClick = onOpenCastSettings) { Text(tr("Настройки трансляции", language)) }
        },
""" + tv_body[old_handler_end:]
tv_component = """package com.example.ecgsimulator

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable

@Composable
internal fun EcgTvConnectionDialog(
    visible: Boolean,
    language: String,
    connected: Boolean,
    onDismiss: () -> Unit,
    onOpenCastSettings: () -> Unit
) {
    if (!visible) return
""" + tv_body + """
}
"""

# Move startup disclaimer dialog into its own component.
startup_block = extract_if("    if (showStartupWarning) {", """    EcgStartupWarningDialog(
        visible = showStartupWarning,
        language = language,
        onAcknowledge = { showStartupWarning = false }
    )""")
startup_component = """package com.example.ecgsimulator

import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.sp

@Composable
internal fun EcgStartupWarningDialog(
    visible: Boolean,
    language: String,
    onAcknowledge: () -> Unit
) {
    if (!visible) return
    val warning = tr("* QTcB рассчитан по формуле Bazett, QTcF — по формуле Fridericia; оба значения являются только учебными оценками. Формы волн и территориальные изменения схематические и не прошли клиническую валидацию. Не использовать приложение для диагностики или выбора лечения.", language)
    AlertDialog(
        onDismissRequest = { },
        title = { Text(tr("Важное предупреждение", language)) },
        text = { Text(warning, color = Color(0xFFFFC66D), fontSize = 12.sp) },
        confirmButton = {
            TextButton(onClick = onAcknowledge) { Text("OK") }
        }
    )
}
"""

# Move the full-screen expanded-lead rendering branch into a component.
expanded_start = source.index("            if (expandedLead != null) {")
expanded_open = source.index("{", expanded_start)
expanded_end = block_end(source, expanded_open)
expanded_block = source[expanded_start:expanded_end + 1]
expanded_body = expanded_block[expanded_block.index("{") + 1:-1]
source = source[:expanded_start] + """            if (expandedLead != null) {
                ExpandedLeadView(
                    lead = expandedLead!!,
                    settings = settings,
                    running = running,
                    displayStyle = displayStyle,
                    simulationTimeMs = traceSimulationTimeMs,
                    language = language,
                    simulationTimeFractionMs = traceSimulationTimeFractionMs,
                    startupRevealSession = phoneStartupRevealSession,
                    waveformCache = phoneWaveformCaches[expandedLead!!],
                    onExit = { expandedLead = null }
                )
            }""" + source[expanded_end + 1:]
expanded_component = """package com.example.ecgsimulator

import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.ui.Modifier
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
internal fun ExpandedLeadView(
    lead: String,
    settings: EcgSettings,
    running: Boolean,
    displayStyle: DisplayStyle,
    simulationTimeMs: androidx.compose.runtime.MutableLongState,
    language: String,
    simulationTimeFractionMs: androidx.compose.runtime.MutableFloatState,
    startupRevealSession: EcgStartupRevealSession,
    waveformCache: EcgWaveformCache?,
    onExit: () -> Unit
) {
    Box(
        Modifier.fillMaxSize()
            .background(if (displayStyle == DisplayStyle.MONITOR) monitorBg else paperBg)
            .pointerInput(lead) { detectTapGestures(onDoubleTap = { onExit() }) }
            .padding(8.dp)
    ) {
        Column(Modifier.fillMaxSize(), verticalArrangement = Arrangement.Center) {
            EcgTrace(
                Modifier.fillMaxWidth().weight(1f),
                settings, lead, running, displayStyle,
                simulationTimeMs, language, simulationTimeFractionMs,
                startupRevealSession, waveformCache
            )
            Spacer(Modifier.height(6.dp))
            Text(
                tr("Двойное нажатие — вернуться к 12 отведениям", language),
                color = if (displayStyle == DisplayStyle.MONITOR) Color.LightGray else Color.DarkGray,
                fontSize = 11.sp
            )
        }
    }
}
"""

# Extract scenario-summary formatting into a domain-specific helper.
summary_start = source.index('                val scenarioSummary = scenarioText("Текущая комбинация", language) + ": " +')
summary_end = source.index("\n                MonitorTopBar(", summary_start)
summary_expr = source[summary_start:summary_end]
source = source[:summary_start] + "                val scenarioSummary = buildScenarioSummary(settings, language)\n" + source[summary_end:]
summary_component = """package com.example.ecgsimulator

internal fun buildScenarioSummary(settings: EcgSettings, language: String): String =
    scenarioText("Текущая комбинация", language) + ": " + settings.selectedScenarioOptionIdsByGroup().mapNotNull { (group, option) ->
        val value = option.legacyLabel
        value.takeIf { it.isNotBlank() && it !in setOf("Без блокады", "Без дополнительных изменений", "Без электролитных изменений", "Без стимуляции") }
            ?.let {
                val title = when (group) {
                    EcgScenarioGroupId.RHYTHM -> "Ритм"
                    EcgScenarioGroupId.CONDUCTION -> "Провод."
                    EcgScenarioGroupId.AXIS -> "ЭОС"
                    EcgScenarioGroupId.MORPHOLOGY -> "Морф."
                    EcgScenarioGroupId.ELECTROLYTE -> "Электр."
                    EcgScenarioGroupId.PACING -> "Стим."
                }
                "$title: ${it.removeSuffix("*")}"
            }
    }.joinToString(" · ")
"""

# Move lifecycle persistence and periodic clock checkpointing into a focused effect owner.
persist_start = source.index("    val latestRunning by rememberUpdatedState(running)")
persist_effect_start = source.index("    DisposableEffect(lifecycleOwner, preferences) {", persist_start)
persist_open = source.index("{", persist_effect_start)
persist_end = block_end(source, persist_open) + 1
source = source[:persist_start] + """    EcgUiLifecyclePersistence(
        lifecycleOwner = lifecycleOwner,
        preferences = preferences,
        preferenceStore = preferenceStore,
        running = running,
        appInForeground = appInForeground,
        simulationTimeMs = simulationTimeMs,
        tvMode = tvMode,
        displayStyle = displayStyle,
        selectedLead = selectedLead
    )
""" + source[persist_end:]
persistence_component = """package com.example.ecgsimulator

import android.content.SharedPreferences
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.MutableLongState
import androidx.compose.runtime.rememberUpdatedState
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.LifecycleOwner
import kotlinx.coroutines.delay

@Composable
internal fun EcgUiLifecyclePersistence(
    lifecycleOwner: LifecycleOwner,
    preferences: SharedPreferences,
    preferenceStore: EcgUiPreferenceStore,
    running: Boolean,
    appInForeground: Boolean,
    simulationTimeMs: MutableLongState,
    tvMode: Boolean,
    displayStyle: DisplayStyle,
    selectedLead: String
) {
    val latestRunning by rememberUpdatedState(running)
    val latestSimulationTimeMs by rememberUpdatedState(simulationTimeMs)
    LaunchedEffect(running, appInForeground) {
        while (running && appInForeground) {
            delay(5_000L)
            preferenceStore.writeSimulationTimeMs(latestSimulationTimeMs.longValue)
        }
    }
    val latestTvMode by rememberUpdatedState(tvMode)
    val latestDisplayStyle by rememberUpdatedState(displayStyle)
    val latestSelectedLead by rememberUpdatedState(selectedLead)
    DisposableEffect(lifecycleOwner, preferences) {
        val uiStateObserver = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_STOP) {
                preferenceStore.writeLifecycleState(
                    latestRunning,
                    latestSimulationTimeMs.longValue,
                    latestTvMode,
                    latestDisplayStyle,
                    latestSelectedLead
                )
            }
        }
        lifecycleOwner.lifecycle.addObserver(uiStateObserver)
        onDispose { lifecycleOwner.lifecycle.removeObserver(uiStateObserver) }
    }
}
"""

# Extract presentation preference writes from the root screen.
prefs_start = source.index("    LaunchedEffect(tvSelectedLead) { preferenceStore.writeTvSelectedLead(tvSelectedLead) }")
prefs_last = "    LaunchedEffect(selectedLead) { preferenceStore.writeSelectedLead(selectedLead) }"
prefs_end = source.index(prefs_last, prefs_start) + len(prefs_last)
source = source[:prefs_start] + """    EcgUiPreferenceEffects(
        preferenceStore = preferenceStore,
        tvSelectedLead = tvSelectedLead,
        tvShowAllLeads = tvShowAllLeads,
        tvSelectedLocalizationId = tvSelectedLocalizationId,
        running = running,
        tvMode = tvMode,
        displayStyle = displayStyle,
        selectedLead = selectedLead
    )
""" + source[prefs_end:]

# Extract the delayed image-export effect.
export_start = source.index("    val saveEcgImage = {")
export_effect_start = source.index("    LaunchedEffect(exportingPhoto) {", export_start)
export_open = source.index("{", export_effect_start)
export_end = block_end(source, export_open) + 1
source = source[:export_start] + """    EcgImageExportEffect(
        exportingPhoto = exportingPhoto,
        onExportFinished = { exportingPhoto = false },
        saveEcgImage = {
            exportEcgImage(context, composeView, screenshotTop, screenshotBottom, language)
        }
    )
""" + source[export_end:]
image_export_component = """package com.example.ecgsimulator

import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import kotlinx.coroutines.delay

@Composable
internal fun EcgImageExportEffect(
    exportingPhoto: Boolean,
    onExportFinished: () -> Unit,
    saveEcgImage: () -> Unit
) {
    LaunchedEffect(exportingPhoto) {
        if (exportingPhoto) {
            delay(120)
            try {
                saveEcgImage()
            } finally {
                onExportFinished()
            }
        }
    }
}
"""
preference_effect_component = """package com.example.ecgsimulator

import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect

@Composable
internal fun EcgUiPreferenceEffects(
    preferenceStore: EcgUiPreferenceStore,
    tvSelectedLead: String,
    tvShowAllLeads: Boolean,
    tvSelectedLocalizationId: String,
    running: Boolean,
    tvMode: Boolean,
    displayStyle: DisplayStyle,
    selectedLead: String
) {
    LaunchedEffect(tvSelectedLead) { preferenceStore.writeTvSelectedLead(tvSelectedLead) }
    LaunchedEffect(tvShowAllLeads) { preferenceStore.writeTvShowAllLeads(tvShowAllLeads) }
    LaunchedEffect(tvSelectedLocalizationId) { preferenceStore.writeTvLocalizationId(tvSelectedLocalizationId) }
    LaunchedEffect(running) { preferenceStore.writeRunning(running) }
    LaunchedEffect(tvMode) { preferenceStore.writeTvMode(tvMode) }
    LaunchedEffect(displayStyle) { preferenceStore.writeDisplayStyle(displayStyle) }
    LaunchedEffect(selectedLead) { preferenceStore.writeSelectedLead(selectedLead) }
}
"""

# Extract TV display projection and its small reset/update effects.
tv_leads_start = source.index("    val tvSelectedLocalizationLeads =")
tv_leads_end = source.index("\n    // Persist infrequently changed presentation state independently of the ECG", tv_leads_start)
source = source[:tv_leads_start] + """    val tvDisplayLeads = resolveTvDisplayLeads(tvSelectedLocalizationId, tvLeadDisplayMode)
""" + source[tv_leads_end:]
reset_marker = "    LaunchedEffect(tvMode) { if (tvMode) expandedLead = null }"
source = source.replace(reset_marker, "    EcgExpandedLeadReset(tvMode) { expandedLead = null }")
side_start = source.index("    SideEffect {\n        tvDisplayController.update(")
side_open = source.index("{", side_start)
side_end = block_end(source, side_open) + 1
source = source[:side_start] + """    EcgTvDisplayUpdate(
        controller = tvDisplayController,
        tvMode = tvMode,
        content = TvDisplayContent(settings, running, displayStyle, traceSimulationTimeMs, traceSimulationTimeFractionMs, language),
        selectedLead = tvSelectedLead,
        showAllLeads = tvShowAllLeads,
        displayLeads = tvDisplayLeads
    )
""" + source[side_end:]
tv_projection_component = """package com.example.ecgsimulator

import androidx.compose.runtime.Composable
import androidx.compose.runtime.SideEffect

internal fun resolveTvDisplayLeads(localizationId: String, leadDisplayMode: String): List<String> {
    val localized = TV_LEAD_LOCALIZATIONS.firstOrNull { it.id == localizationId }?.leads.orEmpty()
    return when {
        localized.isNotEmpty() -> localized
        leadDisplayMode != "standard" -> leadsForDisplayMode(leadDisplayMode)
        else -> emptyList()
    }
}

@Composable
internal fun EcgExpandedLeadReset(tvMode: Boolean, onReset: () -> Unit) {
    androidx.compose.runtime.LaunchedEffect(tvMode) {
        if (tvMode) onReset()
    }
}

@Composable
internal fun EcgTvDisplayUpdate(
    controller: TvDisplayController,
    tvMode: Boolean,
    content: TvDisplayContent,
    selectedLead: String,
    showAllLeads: Boolean,
    displayLeads: List<String>
) {
    SideEffect {
        controller.update(tvMode, content, selectedLead, showAllLeads, displayLeads)
    }
}
"""

# Remove now-extracted warning local state and text.
source = source.replace('var showStartupWarning by rememberSaveable { mutableStateOf(true) }\n', '')
warning_line = next((line for line in source.splitlines(True) if line.startswith("val startupWarning = tr(")), "")
if warning_line:
    source = source.replace(warning_line, "")
ui.write_text(source)

for name, content in {
    "EcgTvConnectionDialog.kt": tv_component,
    "EcgStartupWarningDialog.kt": startup_component,
    "EcgExpandedLeadView.kt": expanded_component,
    "EcgScenarioSummary.kt": summary_component,
    "EcgUiLifecyclePersistence.kt": persistence_component,
    "EcgImageExportEffect.kt": image_export_component,
    "EcgUiPreferenceEffects.kt": preference_effect_component,
    "EcgTvDisplayProjection.kt": tv_projection_component,
}.items():
    path = ROOT / name
    if path.exists(): raise SystemExit(f"{name} already exists")
    path.write_text(content)

gradle = ROOT.parents[5] / "build.gradle.kts"
build = gradle.read_text()
if 'versionName = "1.1.244"' not in build or "versionCode = 354" not in build:
    raise SystemExit("Unexpected base version; expected 1.1.244/354")
gradle.write_text(build.replace("versionCode = 354", "versionCode = 355").replace(
    'versionName = "1.1.244"', 'versionName = "1.1.245"'
))
print("EcgUi.kt:", len(source.splitlines()), "lines")
for name in ("EcgTvConnectionDialog.kt","EcgStartupWarningDialog.kt","EcgExpandedLeadView.kt","EcgScenarioSummary.kt","EcgUiLifecyclePersistence.kt","EcgImageExportEffect.kt","EcgUiPreferenceEffects.kt","EcgTvDisplayProjection.kt"):
    p = ROOT / name
    print(name, len(p.read_text().splitlines()), "lines")
