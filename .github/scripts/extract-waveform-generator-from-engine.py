from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
base = root / "app/src/main/java/com/example/ecgsimulator"
source = base / "EcgEngine.kt"
target = base / "EcgWaveform.kt"
text = source.read_text(encoding="utf-8")

start_marker = "internal fun ecgWave(p: Float, s: EcgSettings, lead: String, vt: Boolean, af: Boolean, beatNo: Int): Float {"
if start_marker not in text:
    raise SystemExit("ecgWave extraction anchor not found; source left unchanged")
if target.exists():
    raise SystemExit("EcgWaveform.kt already exists; refusing to overwrite")

start = text.index(start_marker)
block = text[start:].strip() + "\n"
if not block.endswith("}\n"):
    raise SystemExit("ecgWave function does not end at the expected file boundary")
target.write_text(
    "package com.example.ecgsimulator\n\n"
    "import kotlin.math.PI\n"
    "import kotlin.math.abs\n"
    "import kotlin.math.exp\n"
    "import kotlin.math.sin\n\n"
    "// Pure synthetic ECG waveform synthesis; behavior intentionally unchanged.\n"
    + block,
    encoding="utf-8"
)
source.write_text(text[:start].rstrip() + "\n", encoding="utf-8")
print("Extracted ecgWave() into EcgWaveform.kt without changing its implementation")
