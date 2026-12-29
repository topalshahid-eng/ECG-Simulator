from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
base = root / "app/src/main/java/com/example/ecgsimulator"
source = base / "EcgEngine.kt"
target = base / "EcgScenarioPersistence.kt"
text = source.read_text(encoding="utf-8")

start_marker = "internal fun normalizeScenarioName(value: String): String {"
end_marker = "internal fun safeQtCorrectionInputs(qtMs: Float, heartRate: Float): Pair<Float, Float> {"
if start_marker not in text or end_marker not in text:
    raise SystemExit("Scenario persistence extraction anchors not found; source left unchanged")
if target.exists():
    raise SystemExit("EcgScenarioPersistence.kt already exists; refusing to overwrite")

start = text.index(start_marker)
end = text.index(end_marker, start)
block = text[start:end].rstrip() + "\n"
target.write_text(
    "package com.example.ecgsimulator\n\n"
    "// Scenario/settings serialization and recovery. Kept separate from ECG waveform math.\n"
    + block,
    encoding="utf-8"
)
source.write_text(text[:start] + text[end:], encoding="utf-8")
print("Extracted scenario naming, JSON serialization, settings persistence and backup recovery into EcgScenarioPersistence.kt")
