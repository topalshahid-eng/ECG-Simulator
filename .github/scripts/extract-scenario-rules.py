from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
picker = root / "app/src/main/java/com/example/ecgsimulator/ScenarioPicker.kt"
rules = root / "app/src/main/java/com/example/ecgsimulator/EcgScenarioRules.kt"

source = picker.read_text(encoding="utf-8")
start_marker = "internal fun scenarioIsDominant(value: String): Boolean"
end_marker = "@Composable\ninternal fun ScenarioPicker("
start = source.find(start_marker)
end = source.find(end_marker)
if start < 0 or end < 0 or end <= start:
    if rules.exists() and start < 0:
        print("Scenario rules already extracted; nothing to do.")
        raise SystemExit(0)
    raise SystemExit("Could not locate scenario rule block in ScenarioPicker.kt")

if rules.exists():
    raise SystemExit("EcgScenarioRules.kt already exists; refusing to overwrite.")

block = source[start:end].strip()
rules.write_text(
    "package com.example.ecgsimulator\n\n"
    "// Pure scenario compatibility rules, kept outside the Compose picker.\n"
    + block + "\n",
    encoding="utf-8"
)
source = source[:start] + source[end:]
picker.write_text(source, encoding="utf-8")
print("Extracted scenario dominance and conflict rules into EcgScenarioRules.kt.")
