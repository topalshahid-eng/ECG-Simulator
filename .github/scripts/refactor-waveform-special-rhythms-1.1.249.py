from pathlib import Path

ROOT = Path("source-project/app/src/main/java/com/example/ecgsimulator")
waveform = ROOT / "EcgWaveform.kt"
source = waveform.read_text()

start = source.index('    if (s.rhythm == EcgRhythmKeys.ASYSTOLE) return')
end_marker = '    fun gaussian(center: Float, width: Float, height: Float): Float {'
end = source.index(end_marker, start)
block = source[start:end]
expected = [
    'if (s.rhythm == EcgRhythmKeys.ASYSTOLE)',
    'if (s.rhythm == EcgRhythmKeys.ASYSTOLE_WITH_P_WAVES)',
    'if (s.rhythm == EcgRhythmKeys.VENTRICULAR_FIBRILLATION)',
    'if (s.rhythm == EcgRhythmKeys.VENTRICULAR_FLUTTER)',
    'if (s.effectiveElectrolyte() == "Гиперкалиемия — синусоида")'
]
for marker in expected:
    if marker not in block:
        raise SystemExit(f"Missing special rhythm branch: {marker}")

helper = """package com.example.ecgsimulator

import kotlin.math.PI
import kotlin.math.exp
import kotlin.math.sin

/**
 * Standalone waveform shapes for rhythms that replace the ordinary P-QRS-T cycle.
 * Keep the original Float expression order to preserve the established traces.
 */
internal fun ecgSpecialRhythmWave(p: Float, settings: EcgSettings): Float? {
    val s = settings
""" + block + """    return null
}
"""
target = ROOT / "EcgSpecialRhythmWaveforms.kt"
if target.exists():
    raise SystemExit("EcgSpecialRhythmWaveforms.kt already exists")
target.write_text(helper)
source = source[:start] + '    ecgSpecialRhythmWave(p, s)?.let { return it }\n' + source[end:]
waveform.write_text(source)

gradle = Path("source-project/app/build.gradle.kts")
build = gradle.read_text()
if 'versionName = "1.1.248"' not in build or "versionCode = 358" not in build:
    raise SystemExit("Unexpected base version; expected 1.1.248/358")
gradle.write_text(build.replace("versionCode = 358", "versionCode = 359").replace(
    'versionName = "1.1.248"', 'versionName = "1.1.249"'
))
print("EcgWaveform.kt:", len(source.splitlines()), "lines")
print("EcgSpecialRhythmWaveforms.kt:", len(helper.splitlines()), "lines")
