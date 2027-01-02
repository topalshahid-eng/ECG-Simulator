from pathlib import Path

ROOT = Path("source-project/app/src/main/java/com/example/ecgsimulator")
waveform = ROOT / "EcgWaveform.kt"
source = waveform.read_text()

start_marker = "    val pWave = (when {"
end_marker = '    val lbbb = conductionFinding == "БЛНПГ"'
start = source.index(start_marker)
end = source.index(end_marker, start)
block = source[start:end]
required = [
    "completeBlockAtrialPhase",
    "atrialTachy2to1",
    "variableAtrialFocus",
    "s.pAmplitudeScale.coerceIn(0.5f, 1.8f)"
]
for marker in required:
    if marker not in block:
        raise SystemExit(f"Missing atrial waveform dependency: {marker}")

helper = """package com.example.ecgsimulator

import kotlin.math.exp

/**
 * Synthesizes the P-wave component for the selected atrial rhythm.
 * The original Float expressions and branch order are retained.
 */
internal fun ecgAtrialPWave(
    p: Float,
    s: EcgSettings,
    beatNo: Int,
    rrMs: Float,
    af: Boolean,
    vt: Boolean,
    pvc: Boolean,
    ventricularEctopicRhythm: Boolean,
    flutter: Boolean,
    hyperKSevere: Boolean,
    completeBlock: Boolean,
    completeBlockAtrialPhase: Float,
    completeBlockAtrialRate: Float,
    pCenter: Float,
    avnrt: Boolean,
    avrt: Boolean,
    junctionalRhythm: Boolean,
    atrialEctopicRhythm: Boolean,
    atrialTachy2to1: Boolean,
    atrialMorphology: Int,
    variableAtrialFocus: Boolean,
    pac: Boolean,
    atrialTachycardia: Boolean,
    hyperKModerate: Boolean
): Float {
    fun gaussian(center: Float, width: Float, height: Float): Float {
        val d = (p - center) / width
        return height * exp(-0.5f * d * d)
    }
"""
body = block.replace("    val pWave = ", "    return ", 1)
helper += body + "}\n"

target = ROOT / "EcgAtrialWaveform.kt"
if target.exists():
    raise SystemExit("EcgAtrialWaveform.kt already exists")
target.write_text(helper)

call = """    val pWave = ecgAtrialPWave(
        p, s, beatNo, rrMs, af, vt, pvc, ventricularEctopicRhythm,
        flutter, hyperKSevere, completeBlock, completeBlockAtrialPhase,
        completeBlockAtrialRate, pCenter, avnrt, avrt, junctionalRhythm,
        atrialEctopicRhythm, atrialTachy2to1, atrialMorphology,
        variableAtrialFocus, pac, atrialTachycardia, hyperKModerate
    )
"""
source = source[:start] + call + source[end:]
waveform.write_text(source)

gradle = Path("source-project/app/build.gradle.kts")
build = gradle.read_text()
if 'versionName = "1.1.249"' not in build or "versionCode = 359" not in build:
    raise SystemExit("Unexpected base version; expected 1.1.249/359")
gradle.write_text(build.replace("versionCode = 359", "versionCode = 360").replace(
    'versionName = "1.1.249"', 'versionName = "1.1.250"'
))
print("EcgWaveform.kt:", len(source.splitlines()), "lines")
print("EcgAtrialWaveform.kt:", len(helper.splitlines()), "lines")
