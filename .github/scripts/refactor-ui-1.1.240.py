from pathlib import Path

ROOT = Path("source-project")
PACKAGE = "com/example/ecgsimulator"
ui = ROOT / "app/src/main/java" / PACKAGE / "EcgUi.kt"
source = ui.read_text()

def extract_braced_block(text, marker):
    start = text.index(marker)
    brace = text.index("{", start)
    depth = 0
    in_string = False
    escaped = False
    for i in range(brace, len(text)):
        ch = text[i]
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return start, i + 1, text[start:i + 1]
    raise RuntimeError(f"Unclosed block: {marker}")

marker = '                if (infoDialogSection == "metrics") {'
start, end, block = extract_braced_block(source, marker)
body_start = block.index("{") + 1
body = block[body_start:-1].strip()
body = body.replace("selectedMetricIds = metricCatalogue.map { it.id }.toSet()", "onMetricIdsChange(metricCatalogue.map { it.id }.toSet())")
body = body.replace("selectedMetricIds = emptySet()", "onMetricIdsChange(emptySet())")
body = body.replace("selectedMetricIds = if (metric.id in selectedMetricIds) selectedMetricIds - metric.id else selectedMetricIds + metric.id", "onMetricIdsChange(if (metric.id in selectedMetricIds) selectedMetricIds - metric.id else selectedMetricIds + metric.id)")
body = body.replace("selectedMetricIds = if (checked) selectedMetricIds + metric.id else selectedMetricIds - metric.id", "onMetricIdsChange(if (checked) selectedMetricIds + metric.id else selectedMetricIds - metric.id)")
body = body.replace("selectedMetricIds = defaultMetricIds.toSet()", "onMetricIdsChange(defaultMetricIds)")
body = body.replace("preferenceStore.writeMetricIds(selectedMetricIds)", "")
body = body.replace("showPatternTeachingDialog = false", "onDone()")
component = """package com.example.ecgsimulator

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
internal fun EcgMetricSelectionPanel(
    metricCatalogue: List<MainMetric>,
    selectedMetricIds: Set<String>,
    defaultMetricIds: Set<String>,
    onMetricIdsChange: (Set<String>) -> Unit,
    onDone: () -> Unit
) {
""" + "\n".join("    " + line if line else "" for line in body.splitlines()) + """
}
"""
target = ui.with_name("EcgMetricSelectionPanel.kt")
if target.exists():
    raise SystemExit(f"Refusing to overwrite {target}")
replacement = """                if (infoDialogSection == "metrics") {
                    EcgMetricSelectionPanel(
                        metricCatalogue = metricCatalogue,
                        selectedMetricIds = selectedMetricIds,
                        defaultMetricIds = defaultMetricIds.toSet(),
                        onMetricIdsChange = {
                            selectedMetricIds = it
                            preferenceStore.writeMetricIds(it)
                        },
                        onDone = { showPatternTeachingDialog = false }
                    )
                }"""
updated = source[:start] + replacement + source[end:]
ui.write_text(updated)
target.write_text(component)

gradle = ROOT / "app/build.gradle.kts"
build = gradle.read_text()
if build.count("versionCode = 349") != 1 or build.count('versionName = "1.1.239"') != 1:
    raise SystemExit("Unexpected base version; refusing version bump")
gradle.write_text(build.replace("versionCode = 349", "versionCode = 350").replace('versionName = "1.1.239"', 'versionName = "1.1.240"'))

for path in (ui, target):
    count = len(path.read_text().splitlines())
    print(f"{path}: {count} lines")
    if path == target and count > 500:
        raise SystemExit(f"New component exceeds 500 lines: {path}")
print("Extracted metric selection into a state-hoisted Compose component.")
