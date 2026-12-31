from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
ui = (root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt").read_text(encoding="utf-8")
top = (root / "app/src/main/java/com/example/ecgsimulator/EcgMonitorTopBar.kt").read_text(encoding="utf-8")
loc = (root / "app/src/main/java/com/example/ecgsimulator/EcgLocalization.kt").read_text(encoding="utf-8")
gradle = (root / "app/build.gradle.kts").read_text(encoding="utf-8")

assert 'versionCode = 313' in gradle and 'versionName = "1.1.203"' in gradle
assert ui.count("if (showPatternTeachingDialog)") == 1
assert 'val scenarioSummary = scenarioText("Текущая комбинация", language)' in ui
assert "Text(scenarioSummary," in ui
assert "scenarioSummary" not in top
assert '"Ещё"' not in ui and "за кнопкой «Ещё»" not in ui
assert 'MetricCard(\n                                    "⚙"' in ui
assert "onSettings =" not in ui and "onSettings:" not in top
assert 'DropdownMenuItem(text = { Text(tr("Параметры"' not in top
assert 'Text(tr("Языки", language)' in top
assert "var languagesExpanded by remember" in top
assert "if (languagesExpanded)" in top
assert '"Языки" to "Languages"' in loc
assert '"Языки" to "Dillər"' in loc
assert '"Языки" to "ენები"' in loc
assert "PacingQuickControls(settings" in ui and "PacingStatusStrip(settings" in ui
assert ui.count("ScenarioPicker(") == 1
assert 'listOf("overview" to "Информация", "parameters" to "Параметры", "metrics" to "Карточки")' in ui
print("PASS: Ещё removed; duplicate Parameters item removed from gear; Languages expands to language choices; scenario summary moved into i dialog; existing pacing and scenario UI retained; 1.1.203 (313).")
