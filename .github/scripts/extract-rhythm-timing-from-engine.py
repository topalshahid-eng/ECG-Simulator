from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
base = root / "app/src/main/java/com/example/ecgsimulator"
source = base / "EcgEngine.kt"
target = base / "EcgRhythmTiming.kt"
text = source.read_text(encoding="utf-8")

start_marker = "internal fun pacingQrsCenter(mode: String, dualScenario: Boolean, avDelayMs: Float, rrMs: Float): Float {"
end_marker = "// Measure peak-to-peak voltage from the actual synthetic lead trace."
if start_marker not in text or end_marker not in text:
    raise SystemExit("Rhythm timing extraction anchors not found; source left unchanged")
if target.exists():
    raise SystemExit("EcgRhythmTiming.kt already exists; refusing to overwrite")

start = text.index(start_marker)
end = text.index(end_marker, start)
block = text[start:end].rstrip() + "\n"
target.write_text(
    "package com.example.ecgsimulator\n\n"
    "// Pure rhythm timing, conduction and ventricular activation helpers.\n"
    + block,
    encoding="utf-8"
)
source.write_text(text[:start] + text[end:], encoding="utf-8")
print("Extracted pacing timing, ventricular activation, displayed rate and AV conduction helpers into EcgRhythmTiming.kt")
