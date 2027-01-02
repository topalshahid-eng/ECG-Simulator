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

marker = "    val saveEcgImage = {"
start = source.index(marker)
opening = source.index("{", start)
closing = matching_brace(source, opening)
block = source[start:closing + 1]
body = block[block.index("{") + 1:-1].strip("\n")
replacement = """    val saveEcgImage = {
        exportEcgImage(context, composeView, screenshotTop, screenshotBottom, language)
    }"""
source = source[:start] + replacement + source[closing + 1:]
ui.write_text(source)

helper = ROOT / "app/src/main/java" / PACKAGE / "EcgImageExporter.kt"
if helper.exists():
    raise SystemExit("EcgImageExporter.kt already exists")
helper.write_text("""package com.example.ecgsimulator

import android.content.ContentValues
import android.content.Context
import android.graphics.Bitmap
import android.os.Environment
import android.provider.MediaStore
import android.view.View
import android.widget.Toast
import android.graphics.Canvas as AndroidCanvas

internal fun exportEcgImage(
    context: Context,
    composeView: View,
    screenshotTop: Int,
    screenshotBottom: Int,
    language: String
) {\n""" + body + """\n}\n""")

gradle = ROOT / "app/build.gradle.kts"
build = gradle.read_text()
if 'versionName = "1.1.243"' not in build or "versionCode = 353" not in build:
    raise SystemExit("Unexpected source version; expected 1.1.243/353")
gradle.write_text(build.replace("versionCode = 353", "versionCode = 354").replace(
    'versionName = "1.1.243"', 'versionName = "1.1.244"'
))
for path in (ui, helper):
    print(f"{path}: {len(path.read_text().splitlines())} lines")
if len(helper.read_text().splitlines()) > 500:
    raise SystemExit("New image exporter file exceeds 500 lines")
