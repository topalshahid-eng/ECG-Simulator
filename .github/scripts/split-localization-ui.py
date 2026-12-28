from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
source_path = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
target_path = root / "app/src/main/java/com/example/ecgsimulator/EcgLocalization.kt"
source = source_path.read_text(encoding="utf-8")
start_marker = "@Composable\ninternal fun LanguagePicker("
end_marker = "@Composable\ninternal fun SectionTitle("

if target_path.exists():
    existing = target_path.read_text(encoding="utf-8")
    if "internal fun tr(" in existing and start_marker not in source:
        print("Localization UI already extracted; no changes needed.")
        raise SystemExit(0)
    raise SystemExit("Refusing to overwrite an existing localization file or repeat a partial extraction.")

start = source.find(start_marker)
end = source.find(end_marker, start + len(start_marker))
if start < 0 or end < 0:
    raise SystemExit("Could not locate LanguagePicker-to-SectionTitle extraction range.")
block = source[start:end].rstrip() + "\n"

header = """package com.example.ecgsimulator

import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

"""
target_path.write_text(header + block, encoding="utf-8")
source_path.write_text(source[:start] + source[end:], encoding="utf-8")
print("Extracted LanguagePicker, translation tables, and teaching-text helpers to EcgLocalization.kt")
