from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
pkg = root / "app/src/main/java/com/example/ecgsimulator"
ui = pkg / "EcgUi.kt"
text = ui.read_text()
marker = '    val preferences = remember { context.getSharedPreferences(EcgPreferenceKeys.FILE_NAME, android.content.Context.MODE_PRIVATE) }\n'
if marker not in text:
    raise SystemExit("preferences initialization marker not found")
replacements = {
'''readSettings(
            preferences.getString(EcgPreferenceKeys.SETTINGS, "") ?: "",
            preferences.getString(EcgPreferenceKeys.SETTINGS_BACKUP, "") ?: ""
        )''': "preferenceStore.readSettings()",
'preferences.getBoolean(EcgPreferenceKeys.UI_RUNNING, true)': "preferenceStore.readRunning()",
'preferences.getStringSet(EcgPreferenceKeys.MAIN_METRIC_IDS, null)?.toSet() ?: defaultMetricIds.toSet()': "preferenceStore.readMetricIds(defaultMetricIds.toSet())",
'preferences.getLong(EcgPreferenceKeys.UI_SIMULATION_TIME_MS, 0L).coerceAtLeast(0L)': "preferenceStore.readSimulationTimeMs()",
'preferences.getBoolean(EcgPreferenceKeys.UI_TV_MODE, false)': "preferenceStore.readTvMode()",
'''runCatching { DisplayStyle.valueOf(preferences.getString(EcgPreferenceKeys.UI_DISPLAY_STYLE, DisplayStyle.MONITOR.name) ?: DisplayStyle.MONITOR.name) }.getOrDefault(DisplayStyle.MONITOR)''': "preferenceStore.readDisplayStyle()",
'''(preferences.getString(EcgPreferenceKeys.UI_SELECTED_LEAD, "II") ?: "II").takeIf { it in allLeads } ?: "II"''': 'preferenceStore.readLead(EcgPreferenceKeys.UI_SELECTED_LEAD, "II", allLeads)',
'''(preferences.getString(EcgPreferenceKeys.UI_TV_SELECTED_LEAD, "V7") ?: "V7").takeIf { it in allLeads } ?: "V7"''': 'preferenceStore.readLead(EcgPreferenceKeys.UI_TV_SELECTED_LEAD, "V7", allLeads)',
'preferences.getBoolean(EcgPreferenceKeys.UI_TV_SHOW_ALL_LEADS, true)': "preferenceStore.readTvShowAllLeads()",
'preferences.getString(EcgPreferenceKeys.UI_TV_LOCALIZATION_ID, "") ?: ""': "preferenceStore.readTvLocalizationId()",
'''(preferences.getString(EcgPreferenceKeys.LANGUAGE, "Русский") ?: "Русский").takeIf { it in supportedLanguages } ?: "Русский"''': "preferenceStore.readLanguage(supportedLanguages)",
}
for old, new in replacements.items():
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"expected one occurrence, found {count}: {old[:100]!r}")
    text = text.replace(old, new, 1)
text = text.replace(marker, marker + "    val preferenceStore = remember(preferences) { EcgUiPreferenceStore(preferences) }\n", 1)
ui.write_text(text)
store = pkg / "EcgUiPreferenceStore.kt"
if store.exists():
    raise SystemExit("EcgUiPreferenceStore.kt already exists")
store.write_text("""package com.example.ecgsimulator

import android.content.SharedPreferences

/** Reads persisted UI state while keeping legacy preference keys and defaults stable. */
internal class EcgUiPreferenceStore(private val preferences: SharedPreferences) {
    fun readSettings(): EcgSettings = com.example.ecgsimulator.readSettings(
        preferences.getString(EcgPreferenceKeys.SETTINGS, "") ?: "",
        preferences.getString(EcgPreferenceKeys.SETTINGS_BACKUP, "") ?: ""
    )

    fun readRunning(): Boolean = preferences.getBoolean(EcgPreferenceKeys.UI_RUNNING, true)

    fun readMetricIds(defaults: Set<String>): Set<String> =
        preferences.getStringSet(EcgPreferenceKeys.MAIN_METRIC_IDS, null)?.toSet() ?: defaults

    fun readSimulationTimeMs(): Long =
        preferences.getLong(EcgPreferenceKeys.UI_SIMULATION_TIME_MS, 0L).coerceAtLeast(0L)

    fun readTvMode(): Boolean = preferences.getBoolean(EcgPreferenceKeys.UI_TV_MODE, false)

    fun readDisplayStyle(): DisplayStyle = runCatching {
        DisplayStyle.valueOf(
            preferences.getString(EcgPreferenceKeys.UI_DISPLAY_STYLE, DisplayStyle.MONITOR.name)
                ?: DisplayStyle.MONITOR.name
        )
    }.getOrDefault(DisplayStyle.MONITOR)

    fun readLead(key: String, default: String, validLeads: Collection<String>): String =
        (preferences.getString(key, default) ?: default).takeIf { it in validLeads } ?: default

    fun readTvShowAllLeads(): Boolean =
        preferences.getBoolean(EcgPreferenceKeys.UI_TV_SHOW_ALL_LEADS, true)

    fun readTvLocalizationId(): String =
        preferences.getString(EcgPreferenceKeys.UI_TV_LOCALIZATION_ID, "") ?: ""

    fun readLanguage(supportedLanguages: Collection<String>): String =
        (preferences.getString(EcgPreferenceKeys.LANGUAGE, "Русский") ?: "Русский")
            .takeIf { it in supportedLanguages } ?: "Русский"
}
""")
print("Extracted 10 UI preference reads into EcgUiPreferenceStore.kt")
