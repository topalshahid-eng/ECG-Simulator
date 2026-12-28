from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
source_path = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
target_path = root / "app/src/main/java/com/example/ecgsimulator/EcgMonitorTopBar.kt"
source = source_path.read_text(encoding="utf-8")

start_marker = "@Composable\ninternal fun MonitorTopBar("
start = source.find(start_marker)
if target_path.exists():
    existing = target_path.read_text(encoding="utf-8")
    if "internal fun MonitorTopBar(" in existing and start < 0:
        print("Monitor top bar already extracted; no changes needed.")
        raise SystemExit(0)
    raise SystemExit("Refusing to overwrite an existing monitor top bar file or repeat a partial extraction.")
if start < 0:
    raise SystemExit("Could not locate MonitorTopBar extraction start marker.")

block = source[start:].rstrip() + "\n"
header = """package com.example.ecgsimulator

import android.content.res.Configuration
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

"""

target_path.write_text(header + block, encoding="utf-8")
source_path.write_text(source[:start].rstrip() + "\n", encoding="utf-8")
print("Extracted MonitorTopBar to EcgMonitorTopBar.kt")
