from pathlib import Path

ROOT = Path("source-project")
PACKAGE = "com/example/ecgsimulator"
ui = ROOT / "app/src/main/java" / PACKAGE / "EcgUi.kt"
source = ui.read_text()
marker = '                if (infoDialogSection == "parameters") {'
start = source.index(marker)
open_brace = source.index("{", start)

def matching_brace(text, opening):
    depth = 0
    quoted = False
    escaped = False
    for i in range(opening, len(text)):
        ch = text[i]
        if quoted:
            if escaped:
                escaped = False
            elif ch == "\\\\":
                escaped = True
            elif ch == '"':
                quoted = False
            continue
        if ch == '"':
            quoted = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
    raise SystemExit("Unbalanced Kotlin block")

close_brace = matching_brace(source, open_brace)
body = source[open_brace + 1:close_brace]

# Move settings mutations behind an explicit state callback.
needle = "settings = settings.copy("
while needle in body:
    pos = body.index(needle)
    paren = body.index("(", pos + len("settings = settings.copy"))
    depth = 0
    quoted = False
    escaped = False
    end = None
    for i in range(paren, len(body)):
        ch = body[i]
        if quoted:
            if escaped:
                escaped = False
            elif ch == "\\\\":
                escaped = True
            elif ch == '"':
                quoted = False
            continue
        if ch == '"':
            quoted = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    if end is None:
        raise SystemExit("Could not parse settings.copy expression")
    body = body[:pos] + "onSettingsChange(settings.copy(" + body[paren + 1:end] + ")" + body[end:]

body = body.replace(
    "intervalAssessmentExpanded = !intervalAssessmentExpanded",
    "onIntervalAssessmentExpandedChange(!intervalAssessmentExpanded)"
)
body = body.replace(
    "showPatternTeachingDialog = false",
    "onClose()"
)

replacement = '''                if (infoDialogSection == "parameters") {
                    EcgParameterEditorCard(
                        settings = settings,
                        onSettingsChange = { settings = it },
                        language = language,
                        parametersExpanded = parametersExpanded,
                        intervalAssessmentExpanded = intervalAssessmentExpanded,
                        onIntervalAssessmentExpandedChange = { intervalAssessmentExpanded = it },
                        onClose = { showPatternTeachingDialog = false }
                    )
                }'''
source = source[:start] + replacement + source[close_brace + 1:]
ui.write_text(source)

helper = ROOT / "app/src/main/java" / PACKAGE / "EcgParameterEditorCard.kt"
if helper.exists():
    raise SystemExit("EcgParameterEditorCard.kt already exists")
helper.write_text('''package com.example.ecgsimulator

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.horizontalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
internal fun EcgParameterEditorCard(
    settings: EcgSettings,
    onSettingsChange: (EcgSettings) -> Unit,
    language: String,
    parametersExpanded: Boolean,
    intervalAssessmentExpanded: Boolean,
    onIntervalAssessmentExpandedChange: (Boolean) -> Unit,
    onClose: () -> Unit
) {''' + body + '''
}
''')

gradle = ROOT / "app/build.gradle.kts"
build = gradle.read_text()
if 'versionName = "1.1.241"' not in build or "versionCode = 351" not in build:
    raise SystemExit("Unexpected source version; expected 1.1.241/351")
gradle.write_text(build.replace("versionCode = 351", "versionCode = 352").replace('versionName = "1.1.241"', 'versionName = "1.1.242"'))

for p in (ui, helper):
    print(f"{p}: {len(p.read_text().splitlines())} lines")
if len(helper.read_text().splitlines()) > 500:
    raise SystemExit("New parameter editor file exceeds 500 lines")
if "settings = settings.copy(" in helper.read_text():
    raise SystemExit("Unconverted settings mutation remains in extracted component")
