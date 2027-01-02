from pathlib import Path

ROOT = Path("source-project/app/src/main/java/com/example/ecgsimulator")
waveform = ROOT / "EcgWaveform.kt"
source = waveform.read_text()
start_marker = "    val effectivePr = when {"
end_marker = "    val pWave = ecgAtrialPWave("
start = source.index(start_marker)
end = source.index(end_marker, start)
block = source[start:end]

required = [
    'val completeBlockAtrialPhase = if (completeBlock)',
    'val pCenter = when {',
    's.effectiveConduction() == EcgRhythmKeys.MOBITZ_I'
]
for marker in required:
    if marker not in block:
        raise SystemExit(f"Missing atrial timing component: {marker}")

helper_path = ROOT / "EcgAtrialWaveform.kt"
helper_source = helper_path.read_text()
if "internal fun ecgAtrialTiming(" in helper_source:
    raise SystemExit("Atrial timing helper already exists")

helper = """

/** Beat-level atrial timing decisions shared by the P-wave synthesizer. */
internal data class EcgAtrialTiming(
    val effectivePr: Float,
    val flutter: Boolean,
    val junctionalRhythm: Boolean,
    val ventricularEctopicRhythm: Boolean,
    val atrialEctopicRhythm: Boolean,
    val atrialTachycardia: Boolean,
    val atrialTachy2to1: Boolean,
    val avnrt: Boolean,
    val avrt: Boolean,
    val atrialMorphology: Int,
    val variableAtrialFocus: Boolean,
    val completeBlockAtrialRate: Float,
    val completeBlockAtrialPhase: Float,
    val pCenter: Float
)

/**
 * Resolves atrial timing for one cardiac cycle. The original branch order and
 * Float expressions are retained; only ownership moves out of the renderer.
 */
internal fun ecgAtrialTiming(
    s: EcgSettings,
    context: EcgBeatContext,
    rrMs: Float,
    beatNo: Int,
    completeBlock: Boolean,
    effectiveRate: Float
): EcgAtrialTiming {
${block}    return EcgAtrialTiming(
        effectivePr, flutter, junctionalRhythm, ventricularEctopicRhythm,
        atrialEctopicRhythm, atrialTachycardia, atrialTachy2to1,
        avnrt, avrt, atrialMorphology, variableAtrialFocus,
        completeBlockAtrialRate, completeBlockAtrialPhase, pCenter
    )
}
"""
helper_source += helper
helper_path.write_text(helper_source)

replacement = """    val atrialTiming = ecgAtrialTiming(s, context, rrMs, beatNo, completeBlock, effectiveRate)
    val effectivePr = atrialTiming.effectivePr
    val flutter = atrialTiming.flutter
    val junctionalRhythm = atrialTiming.junctionalRhythm
    val ventricularEctopicRhythm = atrialTiming.ventricularEctopicRhythm
    val atrialEctopicRhythm = atrialTiming.atrialEctopicRhythm
    val atrialTachycardia = atrialTiming.atrialTachycardia
    val atrialTachy2to1 = atrialTiming.atrialTachy2to1
    val avnrt = atrialTiming.avnrt
    val avrt = atrialTiming.avrt
    val atrialMorphology = atrialTiming.atrialMorphology
    val variableAtrialFocus = atrialTiming.variableAtrialFocus
    val completeBlockAtrialRate = atrialTiming.completeBlockAtrialRate
    val completeBlockAtrialPhase = atrialTiming.completeBlockAtrialPhase
    val pCenter = atrialTiming.pCenter
"""
source = source[:start] + replacement + source[end:]
waveform.write_text(source)

gradle = Path("source-project/app/build.gradle.kts")
build = gradle.read_text()
if 'versionName = "1.1.251"' not in build or "versionCode = 361" not in build:
    raise SystemExit("Unexpected base version; expected 1.1.251/361")
gradle.write_text(build.replace("versionCode = 361", "versionCode = 362").replace(
    'versionName = "1.1.251"', 'versionName = "1.1.252"'
))

print("EcgWaveform.kt:", len(source.splitlines()), "lines")
print("EcgAtrialWaveform.kt:", len(helper_source.splitlines()), "lines")
