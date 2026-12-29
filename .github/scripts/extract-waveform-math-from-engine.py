from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
base = root / "app/src/main/java/com/example/ecgsimulator"
source = base / "EcgEngine.kt"
target = base / "EcgWaveformMath.kt"
text = source.read_text(encoding="utf-8")

start_marker = "internal fun safeQtCorrectionInputs(qtMs: Float, heartRate: Float): Pair<Float, Float> {"
end_marker = "// Measure peak-to-peak voltage from the actual synthetic lead trace."
if start_marker not in text or end_marker not in text:
    raise SystemExit("Waveform math extraction anchors not found; source left unchanged")
if target.exists():
    raise SystemExit("EcgWaveformMath.kt already exists; refusing to overwrite")

start = text.index(start_marker)
end = text.index(end_marker, start)
block = text[start:end].rstrip() + "\n"
target.write_text(
    "package com.example.ecgsimulator\n\n"
    "// Pure interval correction and QRS/P-wave morphology calculations.\n"
    + block,
    encoding="utf-8"
)
source.write_text(text[:start] + text[end:], encoding="utf-8")
print("Extracted QT correction, bundle-branch morphology and waveform width helpers into EcgWaveformMath.kt")
