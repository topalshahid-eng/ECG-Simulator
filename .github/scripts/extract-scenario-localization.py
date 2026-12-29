from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
source = root / "app/src/main/java/com/example/ecgsimulator/ScenarioPicker.kt"
target = root / "app/src/main/java/com/example/ecgsimulator/EcgScenarioLocalization.kt"
text = source.read_text(encoding="utf-8")
start_marker = "private val scenarioTranslations = mapOf("
end_marker = "\nprivate fun scenarioText(value: String, language: String): String {"
if start_marker not in text or end_marker not in text:
    raise SystemExit("Scenario localization extraction anchors not found; source left unchanged")
start = text.index(start_marker)
end = text.index(end_marker, start)
tail = text.index("\n}", end) + 2
block = text[start:tail]
if target.exists():
    raise SystemExit("EcgScenarioLocalization.kt already exists; refusing to overwrite")
block = block.replace("private val scenarioTranslations", "private val scenarioTranslations", 1)
block = block.replace("private fun scenarioText", "internal fun scenarioText", 1)
target.write_text(
    "package com.example.ecgsimulator\n\n"
    "// Scenario picker labels and translations, isolated from Compose UI.\n"
    + block + "\n",
    encoding="utf-8"
)
source.write_text(text[:start] + text[tail:], encoding="utf-8")
print("Extracted scenario picker translation catalog into EcgScenarioLocalization.kt")
