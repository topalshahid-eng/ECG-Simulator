from pathlib import Path

ROOT = Path("source-project")
PACKAGE = "com/example/ecgsimulator"
ui = ROOT / "app/src/main/java" / PACKAGE / "EcgUi.kt"
source = ui.read_text()

def matching_brace(text, opening):
    depth = 0
    quoted = False
    escaped = False
    line_comment = False
    block_comment = False
    i = opening
    while i < len(text):
        ch = text[i]
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if line_comment:
            if ch == "\n":
                line_comment = False
        elif block_comment:
            if ch == "*" and nxt == "/":
                block_comment = False
                i += 1
        elif quoted:
            if escaped:
                escaped = False
            elif ch == "\\\\":
                escaped = True
            elif ch == '"':
                quoted = False
        elif ch == "/" and nxt == "/":
            line_comment = True
            i += 1
        elif ch == "/" and nxt == "*":
            block_comment = True
            i += 1
        elif ch == '"':
            quoted = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise SystemExit("Unbalanced Kotlin block")

marker = '                if (showPatternTeachingDialog) {'
start = source.index(marker)
opening = source.index("{", start)
closing = matching_brace(source, opening)
block = source[start:closing + 1]
body = block[block.index("{") + 1:-1]

body = body.replace("showPatternTeachingDialog = false", "onClose()")
body = body.replace("infoDialogSection = section", "onInfoDialogSectionChange(section)")
body = body.replace('infoDialogSection = "metrics"', 'onInfoDialogSectionChange("metrics")')
body = body.replace("simulationTimeMs.longValue", "simulationTimeMs")
body = body.replace("settings = it", "onSettingsChange(it)")
body = body.replace(
    'parametersExpanded = section == "parameters"',
    'onParametersExpandedChange(section == "parameters")'
)
body = body.replace(
    "onSettingsChange = { onSettingsChange(it) }",
    "onSettingsChange = onSettingsChange"
)
body = body.replace(
    "onIntervalAssessmentExpandedChange = { intervalAssessmentExpanded = it }",
    "onIntervalAssessmentExpandedChange = onIntervalAssessmentExpandedChange"
)
body = body.replace("onClose = { onClose() }", "onClose = onClose")
body = body.replace(
    """                        onMetricIdsChange = {
                            selectedMetricIds = it
                            preferenceStore.writeMetricIds(it)
                        },""",
    "                        onMetricIdsChange = onSelectedMetricIdsChange,"
)
if "preferenceStore" in body or "showPatternTeachingDialog" in body or "settings = it" in body:
    raise SystemExit("Unhoisted state reference remains in extracted info dialog")

replacement = """                EcgInfoDialog(
                    settings = settings,
                    onSettingsChange = { settings = it },
                    language = language,
                    scenarioSummary = scenarioSummary,
                    running = running,
                    simulationTimeMs = simulationTimeMs.longValue,
                    infoDialogSection = infoDialogSection,
                    onInfoDialogSectionChange = { infoDialogSection = it },
                    metricCatalogue = metricCatalogue,
                    selectedMetricIds = selectedMetricIds,
                    defaultMetricIds = defaultMetricIds.toSet(),
                    onSelectedMetricIdsChange = {
                        selectedMetricIds = it
                        preferenceStore.writeMetricIds(it)
                    },
                    parametersExpanded = parametersExpanded,
                    onParametersExpandedChange = { parametersExpanded = it },
                    intervalAssessmentExpanded = intervalAssessmentExpanded,
                    onIntervalAssessmentExpandedChange = { intervalAssessmentExpanded = it },
                    onClose = { showPatternTeachingDialog = false }
                )"""
source = source[:start] + replacement + source[closing + 1:]
ui.write_text(source)

helper = ROOT / "app/src/main/java" / PACKAGE / "EcgInfoDialog.kt"
if helper.exists():
    raise SystemExit("EcgInfoDialog.kt already exists")
helper.write_text('''package com.example.ecgsimulator

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
internal fun EcgInfoDialog(
    settings: EcgSettings,
    onSettingsChange: (EcgSettings) -> Unit,
    language: String,
    scenarioSummary: String,
    running: Boolean,
    simulationTimeMs: Long,
    infoDialogSection: String,
    onInfoDialogSectionChange: (String) -> Unit,
    metricCatalogue: List<MainMetric>,
    selectedMetricIds: Set<String>,
    defaultMetricIds: Set<String>,
    onSelectedMetricIdsChange: (Set<String>) -> Unit,
    parametersExpanded: Boolean,
    onParametersExpandedChange: (Boolean) -> Unit,
    intervalAssessmentExpanded: Boolean,
    onIntervalAssessmentExpandedChange: (Boolean) -> Unit,
    onClose: () -> Unit
) {''' + body + '''\n}\n''')

gradle = ROOT / "app/build.gradle.kts"
build = gradle.read_text()
if 'versionName = "1.1.242"' not in build or "versionCode = 352" not in build:
    raise SystemExit("Unexpected source version; expected 1.1.242/352")
gradle.write_text(build.replace("versionCode = 352", "versionCode = 353").replace(
    'versionName = "1.1.242"', 'versionName = "1.1.243"'
))

for path in (ui, helper):
    print(f"{path}: {len(path.read_text().splitlines())} lines")
if len(helper.read_text().splitlines()) > 500:
    raise SystemExit("New info dialog file exceeds 500 lines")
