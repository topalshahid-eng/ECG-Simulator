from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
picker = root / "app/src/main/java/com/example/ecgsimulator/ScenarioPicker.kt"
source = picker.read_text(encoding="utf-8")

anchor = "    val dominant = selected.indexOfFirst { scenarioIsDominant(it) }\n"
if "val selectedIds = selected.mapIndexed" not in source:
    if anchor not in source:
        raise SystemExit("Could not locate ScenarioPicker selected-state anchor.")
    source = source.replace(anchor, anchor + """    val selectedIds = selected.mapIndexed { index, value ->
        EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.values()[index], value)
    }
""", 1)

replacements = {
    "scenarioConflict(selected[dominant], dominant, selected[index], index)": "scenarioConflict(selectedIds[dominant], selectedIds[index])",
    "scenarioConflict(selected[higher], higher, selected[index], index)": "scenarioConflict(selectedIds[higher], selectedIds[index])",
    "scenarioConflict(selected[index], index, value, other)": "scenarioConflict(selectedIds[index], selectedIds[other])",
    "scenarioConflict(option, index, value, other)": "scenarioConflict(EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.values()[index], option), selectedIds[other])",
}
for old, new in replacements.items():
    source = source.replace(old, new)

# applyScenarioSelection works from the same six-value legacy contract, but all
# conflict comparisons now resolve typed identities before entering domain rules.
anchor2 = "    val dominant = selected.indexOfFirst { scenarioIsDominant(it) }\n"
# There are two occurrences; the first belongs to the composable and already has selectedIds.
# Add a separately named typed list only in the selection application function.
fn = source.find("internal fun applyScenarioSelection(")
if fn < 0:
    raise SystemExit("Could not locate applyScenarioSelection.")
tail = source[fn:]
if "val selectedOptionIds =" not in tail:
    if anchor2 not in tail:
        raise SystemExit("Could not locate selection application dominant anchor.")
    tail = tail.replace(anchor2, anchor2 + """    val selectedOptionIds = selected.mapIndexed { index, option ->
        EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.values()[index], option)
    }
""", 1)
tail = tail.replace(
    "scenarioConflict(selected[dominant], dominant, current, index)",
    "scenarioConflict(selectedOptionIds[dominant], selectedOptionIds[index])"
)
tail = tail.replace(
    "scenarioConflict(high, higher, current, index)",
    "scenarioConflict(selectedOptionIds[higher], selectedOptionIds[index])"
)
source = source[:fn] + tail

picker.write_text(source, encoding="utf-8")
print("Migrated ScenarioPicker and selection application conflict checks to typed option identities.")
