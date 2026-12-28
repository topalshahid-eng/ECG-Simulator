from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
picker = root / "app/src/main/java/com/example/ecgsimulator/ScenarioPicker.kt"
ui = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"

s = picker.read_text(encoding="utf-8")
s = s.replace("    onSelect: (Int, String) -> Unit\n", "    onSelect: (EcgScenarioOptionId) -> Unit\n", 1)
s = s.replace(
    "                                            onSelect(index, option)\n",
    """                                            EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.values()[index], option)?.let(onSelect)
""",
    1
)
anchor = "internal fun applyScenarioSelection(settings: EcgSettings, group: Int, value: String): EcgSettings {"
if anchor not in s:
    raise SystemExit("Could not locate legacy applyScenarioSelection entry point.")
if "internal fun applyScenarioSelection(settings: EcgSettings, option: EcgScenarioOptionId)" not in s:
    s = s.replace(anchor, """// Typed UI/domain entry point; the legacy overload remains for saved-state and tests.
internal fun applyScenarioSelection(settings: EcgSettings, option: EcgScenarioOptionId): EcgSettings =
    applyScenarioSelection(settings, option.group.legacyIndex, option.legacyLabel)

""" + anchor, 1)
picker.write_text(s, encoding="utf-8")

u = ui.read_text(encoding="utf-8")
old = """                    onSelect = { groupIndex, choice ->
                        settings = applyScenarioSelection(settings, groupIndex, choice)
                        running = true
                    }
"""
new = """                    onSelect = { option ->
                        settings = applyScenarioSelection(settings, option)
                        running = true
                    }
"""
if old not in u:
    raise SystemExit("Could not locate EcgUi ScenarioPicker callback.")
u = u.replace(old, new, 1)
ui.write_text(u, encoding="utf-8")
print("Migrated ScenarioPicker callback and EcgUi scenario application to typed option IDs.")
