from pathlib import Path

ROOT = Path("source-project/app/src/main/java/com/example/ecgsimulator")
waveform = ROOT / "EcgWaveform.kt"
source = waveform.read_text()

start_marker = "// Immutable context for one lead and one cardiac cycle."
end_marker = "// Preserve the legacy call contract. The cache uses the context overload directly."
start = source.index(start_marker)
end = source.index(end_marker, start)
context_source = source[start:end]
source = source[:start] + source[end:]

# The context/cache layer has no waveform-math imports; keep it dependency-light.
context_file = ROOT / "EcgBeatContext.kt"
if context_file.exists():
    raise SystemExit("EcgBeatContext.kt already exists")
context_file.write_text(
    "package com.example.ecgsimulator\n\n" + context_source.rstrip() + "\n"
)
waveform.write_text(source)

gradle = ROOT.parents[5] / "build.gradle.kts"
build = gradle.read_text()
if 'versionName = "1.1.245"' not in build or "versionCode = 355" not in build:
    raise SystemExit("Unexpected base version; expected 1.1.245/355")
gradle.write_text(build.replace("versionCode = 355", "versionCode = 356").replace(
    'versionName = "1.1.245"', 'versionName = "1.1.246"'
))
print("EcgWaveform.kt:", len(source.splitlines()), "lines")
print("EcgBeatContext.kt:", len(context_file.read_text().splitlines()), "lines")
