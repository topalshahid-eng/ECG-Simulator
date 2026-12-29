from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
base = root / "app/src/main/java/com/example/ecgsimulator"
source = base / "EcgEngine.kt"
target = base / "EcgSimulationClock.kt"
text = source.read_text(encoding="utf-8")

start_marker = "internal fun safeFrameElapsedNanos(frameNanos: Long, previousFrameNanos: Long): Long {"
end_marker = "internal data class WenckebachConduction("
if start_marker not in text or end_marker not in text:
    raise SystemExit("Simulation clock extraction anchors not found; source left unchanged")
if target.exists():
    raise SystemExit("EcgSimulationClock.kt already exists; refusing to overwrite")

start = text.index(start_marker)
end = text.index(end_marker, start)
block = text[start:end].rstrip() + "\n"
target.write_text(
    "package com.example.ecgsimulator\n\n"
    "// Monotonic ECG sweep clock and paper-speed geometry.\n"
    + block,
    encoding="utf-8"
)
source.write_text(text[:start] + text[end:], encoding="utf-8")
print("Extracted safe frame timing, fractional simulation clock, pacing cursor and paper sweep geometry into EcgSimulationClock.kt")
