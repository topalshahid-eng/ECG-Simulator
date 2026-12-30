from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
canvas = root / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
source = canvas.read_text(encoding="utf-8")
old = "for (sampleIndex in 0..sampleCount) {"
new = """// Construct the visible stroke from the right edge toward the left.
        // Time mapping is unchanged, preserving ECG morphology and beat order.
        for (sampleIndex in sampleCount downTo 0) {"""
if source.count(old) != 1:
    raise SystemExit(f"Expected one waveform sampling loop, found {source.count(old)}")
canvas.write_text(source.replace(old, new, 1), encoding="utf-8")
print("Startup waveform path now draws from right to left.")
