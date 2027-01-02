from pathlib import Path

ROOT = Path("source-project/app/src/main/java/com/example/ecgsimulator")
waveform = ROOT / "EcgWaveform.kt"
source = waveform.read_text()

st_start = source.index("    val territorySt = when (morphologyFinding) {")
st_end = source.index("    val fibrillation =", st_start)
st_block = source[st_start:st_end]
st_file = ROOT / "EcgStSegment.kt"
if st_file.exists():
    raise SystemExit("EcgStSegment.kt already exists")
st_header = """package com.example.ecgsimulator

internal data class EcgStSegmentInput(
    val p: Float,
    val settings: EcgSettings,
    val lead: String,
    val morphologyFinding: String,
    val electrolyteFinding: String,
    val isAnterior: Boolean,
    val isInferior: Boolean,
    val isLateral: Boolean,
    val isPosterior: Boolean,
    val isRightVentricular: Boolean,
    val isV1V2: Boolean,
    val pvc: Boolean,
    val qrsCenter: Float,
    val rrMs: Float,
    val tCenter: Float,
    val tWidth: Float,
    val digoxinEffect: Boolean
)

internal fun ecgStSegment(input: EcgStSegmentInput): Float {
    val p = input.p
    val s = input.settings
    val lead = input.lead
    val morphologyFinding = input.morphologyFinding
    val electrolyteFinding = input.electrolyteFinding
    val isAnterior = input.isAnterior
    val isInferior = input.isInferior
    val isLateral = input.isLateral
    val isPosterior = input.isPosterior
    val isRightVentricular = input.isRightVentricular
    val isV1V2 = input.isV1V2
    val pvc = input.pvc
    val qrsCenter = input.qrsCenter
    val rrMs = input.rrMs
    val tCenter = input.tCenter
    val tWidth = input.tWidth
    val digoxinEffect = input.digoxinEffect
    fun gaussian(center: Float, width: Float, height: Float): Float {
        val d = (p - center) / width
        return height * kotlin.math.exp(-0.5f * d * d)
    }
"""
st_file.write_text(st_header + st_block + "    return stShape\n}\n")
st_call = """    val stShape = ecgStSegment(
        EcgStSegmentInput(
            p, s, lead, morphologyFinding, electrolyteFinding, isAnterior, isInferior,
            isLateral, isPosterior, isRightVentricular, isV1V2, pvc, qrsCenter,
            rrMs, tCenter, tWidth, digoxinEffect
        )
    )
"""
source = source[:st_start] + st_call + source[st_end:]

flutter_start = source.index('    val flutterRatio = when (s.rhythm) {')
flutter_end = source.index('    // Oversensing inhibits the pacing output', flutter_start)
flutter_block = source[flutter_start:flutter_end]
flutter_file = ROOT / "EcgAtrialActivity.kt"
if flutter_file.exists():
    raise SystemExit("EcgAtrialActivity.kt already exists")
flutter_header = """package com.example.ecgsimulator

internal fun ecgFlutterWaves(p: Float, rhythm: String, lead: String, flutter: Boolean): Float {
"""
flutter_block = flutter_block.replace("s.rhythm", "rhythm")
flutter_file.write_text(flutter_header + flutter_block + "    return flutterWaves\n}\n")
source = source[:flutter_start] + "    val flutterWaves = ecgFlutterWaves(p, s.rhythm, lead, flutter)\n" + source[flutter_end:]
waveform.write_text(source)

gradle = Path("source-project/app/build.gradle.kts")
build = gradle.read_text()
if 'versionName = "1.1.246"' not in build or "versionCode = 356" not in build:
    raise SystemExit("Unexpected base version; expected 1.1.246/356")
gradle.write_text(build.replace("versionCode = 356", "versionCode = 357").replace(
    'versionName = "1.1.246"', 'versionName = "1.1.247"'
))
print("EcgWaveform.kt:", len(source.splitlines()), "lines")
print("EcgStSegment.kt:", len(st_file.read_text().splitlines()), "lines")
print("EcgAtrialActivity.kt:", len(flutter_file.read_text().splitlines()), "lines")
