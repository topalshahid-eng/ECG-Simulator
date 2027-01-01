from pathlib import Path

ROOT = Path("source-project")
PACKAGE = "com/example/ecgsimulator"
ui = ROOT / "app/src/main/java" / PACKAGE / "EcgUi.kt"
lines = ui.read_text().splitlines()
start = next(i for i, line in enumerate(lines) if line == "                if (tvMode) {")
end = next(i for i in range(start + 1, len(lines)) if lines[i] == "                    }                } else {")
body = lines[start + 1:end] + ["                    }"]

replacements = {
    "settings = settings.copy(speed = tvNextSpeed)": "onSettingsChange(settings.copy(speed = tvNextSpeed))",
    "settings = settings.copy(gain = tvNextGain)": "onSettingsChange(settings.copy(gain = tvNextGain))",
    'tvSelectedLocalizationId = ""': 'onTvSelectedLocalizationIdChange("")',
    'tvSelectedLocalizationId = localization.id': "onTvSelectedLocalizationIdChange(localization.id)",
    'tvLeadDisplayMode = "standard"': 'onTvLeadDisplayModeChange("standard")',
    'tvLeadDisplayMode = "right"': 'onTvLeadDisplayModeChange("right")',
    'tvLeadDisplayMode = "dorsal"': 'onTvLeadDisplayModeChange("dorsal")',
    "tvSelectedLead = lead": "onTvSelectedLeadChange(lead)",
    "tvShowAllLeads = true": "onTvShowAllLeadsChange(true)",
    "tvShowAllLeads = false": "onTvShowAllLeadsChange(false)",
}
component_body = "\n".join(body)
for old, new in replacements.items():
    component_body = component_body.replace(old, new)
component_body = "\n".join(
    line[4:] if line.startswith("                    ") else line
    for line in component_body.splitlines()
)

component = """package com.example.ecgsimulator

import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
internal fun EcgTvLeadSelection(
    settings: EcgSettings,
    onSettingsChange: (EcgSettings) -> Unit,
    tvDisplayController: TvDisplayController,
    language: String,
    tvShowAllLeads: Boolean,
    onTvShowAllLeadsChange: (Boolean) -> Unit,
    tvSelectedLocalizationId: String,
    onTvSelectedLocalizationIdChange: (String) -> Unit,
    tvLeadDisplayMode: String,
    onTvLeadDisplayModeChange: (String) -> Unit,
    tvSelectedLead: String,
    onTvSelectedLeadChange: (String) -> Unit
) {
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(6.dp)) {
""" + "\n".join("        " + line if line else "" for line in component_body.splitlines()) + """
    }
}
"""
target = ui.with_name("EcgTvLeadSelection.kt")
if target.exists():
    raise SystemExit(f"Refusing to overwrite existing component: {target}")
if "tvShowAllLeads =" in component:
    raise SystemExit("A TV state assignment was not converted to a callback")
replacement = """                if (tvMode) {
                    EcgTvLeadSelection(
                        settings = settings,
                        onSettingsChange = { settings = it },
                        tvDisplayController = tvDisplayController,
                        language = language,
                        tvShowAllLeads = tvShowAllLeads,
                        onTvShowAllLeadsChange = { tvShowAllLeads = it },
                        tvSelectedLocalizationId = tvSelectedLocalizationId,
                        onTvSelectedLocalizationIdChange = { tvSelectedLocalizationId = it },
                        tvLeadDisplayMode = tvLeadDisplayMode,
                        onTvLeadDisplayModeChange = { tvLeadDisplayMode = it },
                        tvSelectedLead = tvSelectedLead,
                        onTvSelectedLeadChange = { tvSelectedLead = it }
                    )
                } else {"""
updated = lines[:start] + replacement.splitlines() + lines[end + 1:]
ui.write_text("\n".join(updated) + "\n")
target.write_text(component)

gradle = ROOT / "app/build.gradle.kts"
build = gradle.read_text()
if build.count("versionCode = 348") != 1 or build.count('versionName = "1.1.238"') != 1:
    raise SystemExit("Unexpected base version; refusing version bump")
gradle.write_text(build.replace("versionCode = 348", "versionCode = 349").replace('versionName = "1.1.238"', 'versionName = "1.1.239"'))

for path in (ui, target):
    count = len(path.read_text().splitlines())
    print(f"{path}: {count} lines")
    if count > 500 and path == target:
        raise SystemExit(f"New component exceeds 500 lines: {path}")
print("Extracted TV lead selection into a state-hoisted Compose component.")
