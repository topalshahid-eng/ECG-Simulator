from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
pkg = root / "app/src/main/java/com/example/ecgsimulator"
ui = pkg / "EcgUi.kt"
text = ui.read_text(encoding="utf-8")

replacements = [
('LaunchedEffect(tvSelectedLead) { preferences.edit().putString(EcgPreferenceKeys.UI_TV_SELECTED_LEAD, tvSelectedLead).apply() }',
 'LaunchedEffect(tvSelectedLead) { preferenceStore.writeTvSelectedLead(tvSelectedLead) }'),
('LaunchedEffect(tvShowAllLeads) { preferences.edit().putBoolean(EcgPreferenceKeys.UI_TV_SHOW_ALL_LEADS, tvShowAllLeads).apply() }',
 'LaunchedEffect(tvShowAllLeads) { preferenceStore.writeTvShowAllLeads(tvShowAllLeads) }'),
('LaunchedEffect(tvSelectedLocalizationId) { preferences.edit().putString(EcgPreferenceKeys.UI_TV_LOCALIZATION_ID, tvSelectedLocalizationId).apply() }',
 'LaunchedEffect(tvSelectedLocalizationId) { preferenceStore.writeTvLocalizationId(tvSelectedLocalizationId) }'),
('LaunchedEffect(running) { preferences.edit().putBoolean(EcgPreferenceKeys.UI_RUNNING, running).apply() }',
 'LaunchedEffect(running) { preferenceStore.writeRunning(running) }'),
('LaunchedEffect(tvMode) { preferences.edit().putBoolean(EcgPreferenceKeys.UI_TV_MODE, tvMode).apply() }',
 'LaunchedEffect(tvMode) { preferenceStore.writeTvMode(tvMode) }'),
('LaunchedEffect(displayStyle) { preferences.edit().putString(EcgPreferenceKeys.UI_DISPLAY_STYLE, displayStyle.name).apply() }',
 'LaunchedEffect(displayStyle) { preferenceStore.writeDisplayStyle(displayStyle) }'),
('LaunchedEffect(selectedLead) { preferences.edit().putString(EcgPreferenceKeys.UI_SELECTED_LEAD, selectedLead).apply() }',
 'LaunchedEffect(selectedLead) { preferenceStore.writeSelectedLead(selectedLead) }'),
('''preferences.edit()
                .putLong(EcgPreferenceKeys.UI_SIMULATION_TIME_MS, latestSimulationTimeMs.coerceAtLeast(0L))
                .apply()''',
 'preferenceStore.writeSimulationTimeMs(latestSimulationTimeMs)'),
('''preferences.edit()
                    .putBoolean(EcgPreferenceKeys.UI_RUNNING, latestRunning)
                    .putLong(EcgPreferenceKeys.UI_SIMULATION_TIME_MS, latestSimulationTimeMs.coerceAtLeast(0L))
                    .putBoolean(EcgPreferenceKeys.UI_TV_MODE, latestTvMode)
                    .putString(EcgPreferenceKeys.UI_DISPLAY_STYLE, latestDisplayStyle.name)
                    .putString(EcgPreferenceKeys.UI_SELECTED_LEAD, latestSelectedLead)
                    .commit()''',
 'preferenceStore.writeLifecycleState(latestRunning, latestSimulationTimeMs, latestTvMode, latestDisplayStyle, latestSelectedLead)'),
('preferences.edit().putString(EcgPreferenceKeys.LANGUAGE, it).apply()',
 'preferenceStore.writeLanguage(it)'),
('preferences.edit().putStringSet(EcgPreferenceKeys.MAIN_METRIC_IDS, selectedMetricIds).apply()',
 'preferenceStore.writeMetricIds(selectedMetricIds)'),
]
for old, new in replacements:
    count = text.count(old)
    if count == 0:
        raise SystemExit(f"missing expected EcgUi.kt fragment: {old[:100]!r}")
    text = text.replace(old, new)
ui.write_text(text, encoding="utf-8")

store = pkg / "EcgUiPreferenceStore.kt"
s = store.read_text(encoding="utf-8")
addition = '''
    fun writeRunning(value: Boolean) {
        preferences.edit().putBoolean(EcgPreferenceKeys.UI_RUNNING, value).apply()
    }

    fun writeTvMode(value: Boolean) {
        preferences.edit().putBoolean(EcgPreferenceKeys.UI_TV_MODE, value).apply()
    }

    fun writeDisplayStyle(value: DisplayStyle) {
        preferences.edit().putString(EcgPreferenceKeys.UI_DISPLAY_STYLE, value.name).apply()
    }

    fun writeSelectedLead(value: String) {
        preferences.edit().putString(EcgPreferenceKeys.UI_SELECTED_LEAD, value).apply()
    }

    fun writeTvSelectedLead(value: String) {
        preferences.edit().putString(EcgPreferenceKeys.UI_TV_SELECTED_LEAD, value).apply()
    }

    fun writeTvShowAllLeads(value: Boolean) {
        preferences.edit().putBoolean(EcgPreferenceKeys.UI_TV_SHOW_ALL_LEADS, value).apply()
    }

    fun writeTvLocalizationId(value: String) {
        preferences.edit().putString(EcgPreferenceKeys.UI_TV_LOCALIZATION_ID, value).apply()
    }

    fun writeLanguage(value: String) {
        preferences.edit().putString(EcgPreferenceKeys.LANGUAGE, value).apply()
    }

    fun writeMetricIds(value: Set<String>) {
        preferences.edit().putStringSet(EcgPreferenceKeys.MAIN_METRIC_IDS, value.toSet()).apply()
    }

    fun writeSimulationTimeMs(value: Long) {
        preferences.edit().putLong(EcgPreferenceKeys.UI_SIMULATION_TIME_MS, value.coerceAtLeast(0L)).apply()
    }

    fun writeLifecycleState(
        running: Boolean,
        simulationTimeMs: Long,
        tvMode: Boolean,
        displayStyle: DisplayStyle,
        selectedLead: String
    ): Boolean = preferences.edit()
        .putBoolean(EcgPreferenceKeys.UI_RUNNING, running)
        .putLong(EcgPreferenceKeys.UI_SIMULATION_TIME_MS, simulationTimeMs.coerceAtLeast(0L))
        .putBoolean(EcgPreferenceKeys.UI_TV_MODE, tvMode)
        .putString(EcgPreferenceKeys.UI_DISPLAY_STYLE, displayStyle.name)
        .putString(EcgPreferenceKeys.UI_SELECTED_LEAD, selectedLead)
        .commit()
'''
if "fun writeLifecycleState(" in s:
    raise SystemExit("preference writes already extracted")
s = s.rsplit("\n}", 1)[0] + addition + "\n}\n"
store.write_text(s, encoding="utf-8")
print("Moved UI preference writes into EcgUiPreferenceStore.")
