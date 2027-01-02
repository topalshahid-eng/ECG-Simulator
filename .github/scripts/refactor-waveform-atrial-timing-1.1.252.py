from pathlib import Path
import re

ROOT = Path("source-project/app/src/main/java/com/example/ecgsimulator")
waveform = ROOT / "EcgWaveform.kt"
source = waveform.read_text()
original = source

def span(start_marker, end_marker):
    start = original.index(start_marker)
    end = original.index(end_marker, start)
    return original[start:end], start, end

pr, pr_start, pr_end = span(
    "    // In complete AV block, atrial activity is independent of the ventricular cycle.",
    "    val flutter = s.rhythm == EcgRhythmKeys.ATRIAL_FLUTTER"
)
flutter, flutter_start, flutter_end = span(
    "    val flutter = s.rhythm == EcgRhythmKeys.ATRIAL_FLUTTER",
    "    val ventricularEctopicRhythm ="
)
atrial_flags, flags_start, flags_end = span(
    "    val atrialEctopicRhythm =",
    "    val pacingFaultMode ="
)
atrial_timing, timing_start, timing_end = span(
    "    val variableAtrialFocus = multifocalAtrialTachycardia || wanderingAtrialPacemaker",
    "    val pWave = ecgAtrialPWave("
)

for start, end in sorted([
    (pr_start, pr_end),
    (flutter_start, flutter_end),
    (flags_start, flags_end),
    (timing_start, timing_end)
], reverse=True):
    source = source[:start] + source[end:]

pr = pr.replace("wenckebach?.prMs", "wenckebachPr")
pr = pr.replace("mobitzIIConduction?.prMs", "mobitzIIPr")

helper_path = ROOT / "EcgAtrialWaveform.kt"
helper_source = helper_path.read_text()
if "internal fun ecgAtrialTiming(" in helper_source:
    raise SystemExit("Atrial timing helper already exists")

helper = """
 
/** Beat-level atrial activation timing, independent from ventricular morphology. */
internal data class EcgAtrialTiming(
    val effectivePr: Float,
    val flutter: Boolean,
    val junctionalRhythm: Boolean,
    val atrialEctopicRhythm: Boolean,
    val atrialTachycardia: Boolean,
    val variableAtrialFocus: Boolean,
    val atrialMorphology: Int,
    val atrialTachy2to1: Boolean,
    val avnrt: Boolean,
    val avrt: Boolean,
    val antidromicAvrt: Boolean,
    val completeBlockAtrialRate: Float,
    val completeBlockAtrialPhase: Float,
    val pCenter: Float
)

internal fun ecgAtrialTiming(
    s: EcgSettings,
    context: EcgBeatContext,
    beatNo: Int,
    rrMs: Float,
    p: Float,
    effectiveRate: Float,
    completeBlock: Boolean,
    pac: Boolean,
    atrialPaced: Boolean,
    dualPaced: Boolean,
    wenckebachPr: Float?,
    mobitzIIPr: Float?,
    electrolyteFinding: String
): EcgAtrialTiming {
"""
helper += pr + flutter + atrial_flags + atrial_timing
helper += """
    return EcgAtrialTiming(
        effectivePr, flutter, junctionalRhythm, atrialEctopicRhythm, atrialTachycardia,
        variableAtrialFocus, atrialMorphology, atrialTachy2to1, avnrt, avrt,
        antidromicAvrt, completeBlockAtrialRate, completeBlockAtrialPhase, pCenter
    )
}
"""
helper_source += helper
helper_path.write_text(helper_source)

call = """    val atrialTiming = ecgAtrialTiming(
        s, context, beatNo, rrMs, p, effectiveRate, completeBlock, pac, atrialPaced, dualPaced,
        wenckebach?.prMs, mobitzIIConduction?.prMs, electrolyteFinding
    )
"""
needle = '    val tricyclicOverdose = electrolyteFinding == "Отравление трициклическими антидепрессантами"'
if needle not in source:
    raise SystemExit("Could not locate atrial timing insertion point")
source = source.replace(needle, call + needle, 1)

# Consume the typed result directly; avoid a parallel set of local aliases.
call_end = source.index("    val tricyclicOverdose =")
head, tail = source[:call_end], source[call_end:]
for name in [
    "effectivePr", "flutter", "junctionalRhythm", "atrialEctopicRhythm",
    "atrialTachycardia", "variableAtrialFocus", "atrialMorphology",
    "atrialTachy2to1", "avnrt", "avrt", "antidromicAvrt",
    "completeBlockAtrialRate", "completeBlockAtrialPhase", "pCenter"
]:
    tail = re.sub(rf"(?<![.\\w]){name}\\b", f"atrialTiming.{name}", tail)
source = head + tail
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
