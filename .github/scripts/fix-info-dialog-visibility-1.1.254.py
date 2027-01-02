from pathlib import Path

ROOT = Path("source-project")
BUILD = ROOT / "app/build.gradle.kts"
UI = ROOT / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"

build = BUILD.read_text()
if 'versionName = "1.1.253"' not in build or "versionCode = 363" not in build:
    raise SystemExit("Unexpected base version; expected 1.1.253/363")

source = UI.read_text()
call = """                EcgInfoDialog(
                    settings = settings,
                    onSettingsChange = { settings = it },
                    language = language,
                    scenarioSummary = scenarioSummary,
                    running = running,
                    simulationTimeMs = simulationTimeMs.longValue,
                    infoDialogSection = infoDialogSection,
                    onInfoDialogSectionChange = { infoDialogSection = it },
                    metricCatalogue = metricCatalogue,
                    selectedMetricIds = selectedMetricIds,
                    defaultMetricIds = defaultMetricIds.toSet(),
                    onSelectedMetricIdsChange = {
                        selectedMetricIds = it
                        preferenceStore.writeMetricIds(it)
                    },
                    parametersExpanded = parametersExpanded,
                    onParametersExpandedChange = { parametersExpanded = it },
                    intervalAssessmentExpanded = intervalAssessmentExpanded,
                    onIntervalAssessmentExpandedChange = { intervalAssessmentExpanded = it },
                    onClose = { showPatternTeachingDialog = false }
                )
"""
if source.count(call) != 1:
    raise SystemExit("Expected exactly one unconditional EcgInfoDialog call block")

guarded = """                if (showPatternTeachingDialog) {
""" + call + """                }
"""
source = source.replace(call, guarded, 1)
if "if (showPatternTeachingDialog) {\n" + call not in source:
    raise SystemExit("Info dialog visibility guard was not applied")
UI.write_text(source)

BUILD.write_text(build.replace("versionCode = 363", "versionCode = 364").replace(
    'versionName = "1.1.253"', 'versionName = "1.1.254"'
))

# A source-level regression assertion complements the Android unit suite:
# the info dialog must only be composed inside the explicit visibility guard.
check = UI.read_text()
guard_index = check.index("if (showPatternTeachingDialog) {")
dialog_index = check.index("EcgInfoDialog(", guard_index)
close_index = check.index("onClose = { showPatternTeachingDialog = false }", dialog_index)
block_end = check.index("\n                }", close_index)
if not (guard_index < dialog_index < close_index < block_end):
    raise SystemExit("Info dialog is not enclosed by its visibility guard")
print("Info dialog visibility guard verified; version 1.1.254 (364).")
