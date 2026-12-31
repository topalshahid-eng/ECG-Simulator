from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
ui = (root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt").read_text(encoding="utf-8")
gradle = (root / "app/build.gradle.kts").read_text(encoding="utf-8")

assert 'versionCode = 312' in gradle and 'versionName = "1.1.202"' in gradle
assert ui.count("if (showPatternTeachingDialog)") == 1
assert ui.count('Dialog(onDismissRequest = { showPatternTeachingDialog = false })') == 1
assert "metricPickerExpanded" not in ui
assert ui.count("PacingQuickControls(settings") == 1
assert ui.count("PacingStatusStrip(settings") == 1
assert '"overview" to "Информация"' in ui
assert '"parameters" to "Параметры"' in ui
assert '"metrics" to "Карточки"' in ui
assert 'infoDialogSection = "parameters"; parametersExpanded = true; showPatternTeachingDialog = true' in ui
assert 'infoDialogSection = "metrics"; showPatternTeachingDialog = true' in ui
assert 'infoDialogSection = "overview"; showPatternTeachingDialog = true' in ui

modal_start = ui.index("if (showPatternTeachingDialog)")
modal_end = ui.index("if (tvMode)", modal_start)
modal = ui[modal_start:modal_end]
for token in (
    "PacingQuickControls(settings",
    "PacingStatusStrip(settings",
    "metricCatalogue.forEach",
    "IntervalAssessmentCard(",
    "ParameterSlider(",
):
    assert token in modal, f"Missing section content in shared dialog: {token}"
assert "verticalScroll(rememberScrollState())" in modal
assert "metricCatalogue" in ui[:modal_start], "Metric catalogue must be declared before the shared dialog"
assert ui.count("ScenarioPicker(") == 1, "Scenario picker should remain unchanged"
assert "ScenarioPicker(" in ui[modal_end:]
print("PASS: one i-button dialog contains information, pacing, all parameter controls and metric-card selection; version 1.1.202 (312).")
