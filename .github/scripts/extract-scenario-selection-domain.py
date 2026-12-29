from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
source = root / "app/src/main/java/com/example/ecgsimulator/ScenarioPicker.kt"
target = root / "app/src/main/java/com/example/ecgsimulator/EcgScenarioSelection.kt"
text = source.read_text(encoding="utf-8")
start_marker = "internal fun scenarioSelections(settings: EcgSettings): List<String> {"
end_marker = "private val scenarioTranslations = mapOf("
if start_marker not in text or end_marker not in text:
    raise SystemExit("Scenario selection extraction anchors not found; source left unchanged")
start = text.index(start_marker)
end = text.index(end_marker, start)
block = text[start:end].rstrip() + "\n"
if target.exists():
    raise SystemExit("EcgScenarioSelection.kt already exists; refusing to overwrite")
target.write_text(
    "package com.example.ecgsimulator\n\n"
    "// Pure scenario-selection domain logic, independent of Compose UI.\n"
    + block,
    encoding="utf-8"
)
source.write_text(text[:start] + text[end:], encoding="utf-8")
print("Extracted scenarioSelections and typed/legacy applyScenarioSelection into EcgScenarioSelection.kt")
