from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
base = root / "app/src/main/java/com/example/ecgsimulator"
source = base / "EcgEngine.kt"
target = base / "EcgQrsMeasurement.kt"
text = source.read_text(encoding="utf-8")

start_marker = "// Measure peak-to-peak voltage from the actual synthetic lead trace."
if start_marker not in text:
    raise SystemExit("QRS measurement extraction anchor not found; source left unchanged")
if target.exists():
    raise SystemExit("EcgQrsMeasurement.kt already exists; refusing to overwrite")

start = text.index(start_marker)
block = text[start:].strip() + "\n"
if "internal fun measureQrsPeakToPeak(" not in block or not block.endswith("}\n"):
    raise SystemExit("QRS measurement block did not match expected structure")
target.write_text(
    "package com.example.ecgsimulator\n\n"
    "// Lead-specific QRS voltage measurement using the synthesized ECG trace.\n"
    + block,
    encoding="utf-8"
)
source.write_text(text[:start].rstrip() + "\n", encoding="utf-8")
print("Extracted measureQrsPeakToPeak() into EcgQrsMeasurement.kt")
