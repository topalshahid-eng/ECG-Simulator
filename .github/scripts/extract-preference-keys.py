from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
package_dir = root / "app/src/main/java/com/example/ecgsimulator"
ui_file = package_dir / "EcgUi.kt"
engine_file = package_dir / "EcgEngine.kt"

keys = {
    "ecg_simulator": "FILE_NAME",
    "settings": "SETTINGS",
    "settings_backup": "SETTINGS_BACKUP",
    "ui_running": "UI_RUNNING",
    "main_metric_ids": "MAIN_METRIC_IDS",
    "ui_simulation_time_ms": "UI_SIMULATION_TIME_MS",
    "ui_tv_mode": "UI_TV_MODE",
    "ui_display_style": "UI_DISPLAY_STYLE",
    "ui_selected_lead": "UI_SELECTED_LEAD",
    "ui_tv_selected_lead": "UI_TV_SELECTED_LEAD",
    "ui_tv_show_all_leads": "UI_TV_SHOW_ALL_LEADS",
    "ui_tv_localization_id": "UI_TV_LOCALIZATION_ID",
    "language": "LANGUAGE",
}

for path in (ui_file, engine_file):
    source = path.read_text(encoding="utf-8")
    for literal, name in keys.items():
        source = source.replace(f'"{literal}"', f"EcgPreferenceKeys.{name}")
    path.write_text(source, encoding="utf-8")

declarations = "\n".join(
    f'    const val {name} = "{literal}"'
    for literal, name in keys.items()
)
out = package_dir / "EcgPreferenceKeys.kt"
out.write_text(
    "package com.example.ecgsimulator\n\n"
    "/** Stable SharedPreferences identifiers. Keep values unchanged for upgrade compatibility. */\n"
    "internal object EcgPreferenceKeys {\n"
    + declarations
    + "\n}\n",
    encoding="utf-8"
)

test_dir = root / "app/src/test/java/com/example/ecgsimulator"
test_dir.mkdir(parents=True, exist_ok=True)
test = test_dir / "EcgPreferenceKeysTest.kt"
test.write_text(r'''package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertEquals
import org.junit.Test

class EcgPreferenceKeysTest {
    @Test
    fun preferenceKeysRemainUnique() {
        val keys = listOf(
            EcgPreferenceKeys.FILE_NAME,
            EcgPreferenceKeys.SETTINGS,
            EcgPreferenceKeys.SETTINGS_BACKUP,
            EcgPreferenceKeys.UI_RUNNING,
            EcgPreferenceKeys.MAIN_METRIC_IDS,
            EcgPreferenceKeys.UI_SIMULATION_TIME_MS,
            EcgPreferenceKeys.UI_TV_MODE,
            EcgPreferenceKeys.UI_DISPLAY_STYLE,
            EcgPreferenceKeys.UI_SELECTED_LEAD,
            EcgPreferenceKeys.UI_TV_SELECTED_LEAD,
            EcgPreferenceKeys.UI_TV_SHOW_ALL_LEADS,
            EcgPreferenceKeys.UI_TV_LOCALIZATION_ID,
            EcgPreferenceKeys.LANGUAGE
        )
        assertEquals(keys.size, keys.toSet().size)
    }

    @Test
    fun persistedPreferenceNamesStayBackwardCompatible() {
        assertEquals("ecg_simulator", EcgPreferenceKeys.FILE_NAME)
        assertEquals("settings", EcgPreferenceKeys.SETTINGS)
        assertEquals("settings_backup", EcgPreferenceKeys.SETTINGS_BACKUP)
        assertEquals("ui_running", EcgPreferenceKeys.UI_RUNNING)
        assertEquals("main_metric_ids", EcgPreferenceKeys.MAIN_METRIC_IDS)
        assertEquals("ui_simulation_time_ms", EcgPreferenceKeys.UI_SIMULATION_TIME_MS)
        assertEquals("ui_tv_mode", EcgPreferenceKeys.UI_TV_MODE)
        assertEquals("ui_display_style", EcgPreferenceKeys.UI_DISPLAY_STYLE)
        assertEquals("ui_selected_lead", EcgPreferenceKeys.UI_SELECTED_LEAD)
        assertEquals("ui_tv_selected_lead", EcgPreferenceKeys.UI_TV_SELECTED_LEAD)
        assertEquals("ui_tv_show_all_leads", EcgPreferenceKeys.UI_TV_SHOW_ALL_LEADS)
        assertEquals("ui_tv_localization_id", EcgPreferenceKeys.UI_TV_LOCALIZATION_ID)
        assertEquals("language", EcgPreferenceKeys.LANGUAGE)
    }
}
'''.replace("import org.junit.Assert.assertEquals\nimport org.junit.Assert.assertEquals\n","import org.junit.Assert.assertEquals\n"), encoding="utf-8")

print(f"Extracted {len(keys)} stable preference identifiers into {out}")
