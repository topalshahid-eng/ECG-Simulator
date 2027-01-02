from pathlib import Path

ROOT = Path("source-project/app/src/main/java/com/example/ecgsimulator")
waveform = ROOT / "EcgWaveform.kt"
source = waveform.read_text()
start_marker = '    val pathologicalQ = when (morphologyFinding) {'
end_marker = '    val tAmplitude = when {'
start = source.index(start_marker)
end = source.index(end_marker, start)
block = source[start:end]

required = [
    'val qAmplitude = when {',
    'val rAmplitude = when {',
    'val sAmp = when {',
    'val bundleComponents = bundleBranchComponents(conductionFinding, lead)',
    'val deltaWave = if (preexcitedWideQrs)'
]
for marker in required:
    if marker not in block:
        raise SystemExit(f"Missing QRS morphology block: {marker}")

helper = """package com.example.ecgsimulator

import kotlin.math.exp
import kotlin.math.sin

internal data class EcgQrsMorphology(
    val q: Float,
    val r: Float,
    val rUpstrokeShoulder: Float,
    val rDownstrokeShoulder: Float,
    val waveS: Float,
    val rPrime: Float,
    val avnrtPseudoR: Float,
    val terminalS: Float,
    val lateralNotch: Float,
    val deltaWave: Float,
    val qWidth: Float,
    val qAmplitude: Float,
    val rAmplitude: Float,
    val sAmplitude: Float
)

/**
 * Lead-specific intrinsic QRS contour. Original branch order and Float
 * arithmetic are retained to keep established teaching traces stable.
 */
internal fun ecgQrsMorphology(
    p: Float,
    s: EcgSettings,
    lead: String,
    morphologyFinding: String,
    conductionFinding: String,
    rrMs: Float,
    beatNo: Int,
    qrsCenter: Float,
    qrsWidth: Float,
    fascicular: FascicularQrsComponents,
    isAnterior: Boolean,
    isInferior: Boolean,
    isLateral: Boolean,
    isV1V2: Boolean,
    isPosterior: Boolean,
    isRightVentricular: Boolean,
    posteriorReciprocal: Boolean,
    pvc: Boolean,
    vt: Boolean,
    lbbb: Boolean,
    rbbb: Boolean,
    preexcitedWideQrs: Boolean,
    nonspecificIvcd: Boolean,
    ventricularPaced: Boolean,
    dualPaced: Boolean,
    pacingFault: Boolean,
    avnrt: Boolean,
    tricyclicOverdose: Boolean,
    lvh: Boolean,
    rvh: Boolean
): EcgQrsMorphology {
    fun gaussian(center: Float, width: Float, height: Float): Float {
        val d = (p - center) / width
        return height * exp(-0.5f * d * d)
    }
"""
helper += block
helper += """    return EcgQrsMorphology(
        q, r, rUpstrokeShoulder, rDownstrokeShoulder, waveS,
        rPrime, avnrtPseudoR, terminalS, lateralNotch, deltaWave,
        qWidth, qAmplitude, rAmplitude, sAmp
    )
}
"""
target = ROOT / "EcgQrsMorphology.kt"
if target.exists():
    raise SystemExit("EcgQrsMorphology.kt already exists")
target.write_text(helper)

call = """    val qrsMorphology = ecgQrsMorphology(
        p, s, lead, morphologyFinding, conductionFinding, rrMs, beatNo,
        qrsCenter, qrsWidth, fascicular, isAnterior, isInferior, isLateral,
        isV1V2, isPosterior, isRightVentricular, posteriorReciprocal, pvc,
        vt, lbbb, rbbb, preexcitedWideQrs, nonspecificIvcd, ventricularPaced,
        dualPaced, pacingFault, avnrt, tricyclicOverdose, lvh, rvh
    )
    val q = qrsMorphology.q
    val r = qrsMorphology.r
    val rUpstrokeShoulder = qrsMorphology.rUpstrokeShoulder
    val rDownstrokeShoulder = qrsMorphology.rDownstrokeShoulder
    val waveS = qrsMorphology.waveS
    val rPrime = qrsMorphology.rPrime
    val avnrtPseudoR = qrsMorphology.avnrtPseudoR
    val terminalS = qrsMorphology.terminalS
    val lateralNotch = qrsMorphology.lateralNotch
    val deltaWave = qrsMorphology.deltaWave
    val qWidth = qrsMorphology.qWidth
    val qAmplitude = qrsMorphology.qAmplitude
    val rAmplitude = qrsMorphology.rAmplitude
    val sAmp = qrsMorphology.sAmplitude
"""
source = source[:start] + call + source[end:]
waveform.write_text(source)

gradle = Path("source-project/app/build.gradle.kts")
build = gradle.read_text()
if 'versionName = "1.1.250"' not in build or "versionCode = 360" not in build:
    raise SystemExit("Unexpected base version; expected 1.1.250/360")
gradle.write_text(build.replace("versionCode = 360", "versionCode = 361").replace(
    'versionName = "1.1.250"', 'versionName = "1.1.251"'
))
print("EcgWaveform.kt:", len(source.splitlines()), "lines")
print("EcgQrsMorphology.kt:", len(helper.splitlines()), "lines")
