from pathlib import Path
import sys
root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
ui = (root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt").read_text(encoding="utf-8")
gradle = (root / "app/build.gradle.kts").read_text(encoding="utf-8")
assert 'versionCode = 311' in gradle and 'versionName = "1.1.201"' in gradle
assert ui.count("PacingQuickControls(settings") == 1
assert ui.count("PacingStatusStrip(settings") == 1
assert ".clickable { showPatternTeachingDialog = true }" in ui
start = ui.index("if (showPatternTeachingDialog)")
end = ui.index("var showStartupWarning", start)
popup = ui[start:end]
assert "PacingQuickControls(settings" in popup
assert "PacingStatusStrip(settings" in popup
assert ".heightIn(max = 560.dp)" in popup and ".verticalScroll(rememberScrollState())" in popup
assert "Учебное пояснение шаблона" in popup
main_start = ui.index("val displayedRate")
main_end = ui.index("if (tvMode)", main_start)
main = ui[main_start:main_end]
assert "PacingQuickControls(settings" not in main
assert "PacingStatusStrip(settings" not in main
print("UI invariants verified: pacing controls/status are only inside the existing i-button popup; version 1.1.201 (311).")