from pathlib import Path

ROOT = Path("source-project")
PACKAGE = "com/example/ecgsimulator"
ui = ROOT / "app/src/main/java" / PACKAGE / "EcgUi.kt"
text = ui.read_text()
marker = "                val metricCatalogue = listOf("
start = text.index(marker)
open_paren = text.index("(", start + len("                val metricCatalogue = listOf"))
depth = 0
in_string = False
escaped = False
end = None
for i in range(open_paren, len(text)):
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
    elif ch == "(":
        depth += 1
    elif ch == ")":
        depth -= 1
        if depth == 0:
            end = i + 1
            break
if end is None:
    raise SystemExit("Could not locate metric catalogue expression")
expression = text[open_paren + 1:end - 1].strip()
replacement = """                val metricCatalogue = buildMainMetricCatalogue(
                    settings = settings,
                    language = language,
                    displayedRate = displayedRate,
                    asystole = asystole,
                    atrialFibrillation = atrialFibrillation,
                    flutter = flutter,
                    qtcb = qtcb,
                    qtcFValue = qtcFValue
                )"""
ui.write_text(text[:start] + replacement + text[end:])
helper = ROOT / "app/src/main/java" / PACKAGE / "EcgMetricCatalogue.kt"
if helper.exists():
    raise SystemExit("EcgMetricCatalogue.kt already exists")
helper.write_text("""package com.example.ecgsimulator

import androidx.compose.ui.graphics.Color

internal fun buildMainMetricCatalogue(
    settings: EcgSettings,
    language: String,
    displayedRate: Float,
    asystole: Boolean,
    atrialFibrillation: Boolean,
    flutter: Boolean,
    qtcb: Float?,
    qtcFValue: Float?
): List<MainMetric> {
    val rrMsValue = if (displayedRate > 0f) 60000f / displayedRate else null
    return listOf(
""" + "\n".join("        " + line.strip() for line in expression.splitlines()) + """
    )
}
""")
gradle = ROOT / "app/build.gradle.kts"
build = gradle.read_text()
if 'versionName = "1.1.240"' not in build or "versionCode = 350" not in build:
    raise SystemExit("Unexpected source version; expected 1.1.240/350")
gradle.write_text(build.replace("versionCode = 350", "versionCode = 351").replace('versionName = "1.1.240"', 'versionName = "1.1.241"'))
for p in (ui, helper):
    print(f"{p}: {len(p.read_text().splitlines())} lines")
if len(helper.read_text().splitlines()) > 500:
    raise SystemExit("New metric catalogue file exceeds 500 lines")
