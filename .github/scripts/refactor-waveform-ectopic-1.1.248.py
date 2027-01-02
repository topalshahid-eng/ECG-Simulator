from pathlib import Path

ROOT = Path("source-project/app/src/main/java/com/example/ecgsimulator")
waveform = ROOT / "EcgWaveform.kt"
source = waveform.read_text()

qrs_start = source.index("val ventricularParasystoleQrs = ventricularParasystoleQrsPhase?.let")
qrs_end = source.index("    // Narrow pacing artifacts", qrs_start)
qrs_block = source[qrs_start:qrs_end]
atrial_phase_decl = "val atrialParasystoleQrsPhase = context.atrialParasystoleQrsPhase\n"
if atrial_phase_decl not in qrs_block:
    raise SystemExit("Atrial parasystole phase declaration not found")
qrs_block = qrs_block.replace(atrial_phase_decl, "")

t_start = source.index("val atrialParasystoleT = atrialParasystoleQrsPhase?.let")
t_end = source.index("    val u = uWave", t_start)
t_block = source[t_start:t_end]

helper = """package com.example.ecgsimulator

internal data class EcgEctopicMorphology(
    val atrialQrs: Float,
    val ventricularQrs: Float,
    val atrialT: Float,
    val ventricularT: Float
)

internal fun ecgEctopicMorphology(
    p: Float,
    lead: String,
    qrsWidth: Float,
    tWidth: Float,
    tLeadScale: Float,
    atrialPhase: Float?,
    ventricularPhase: Float?,
    fusion: VentricularParasystoleFusionMorphology?
): EcgEctopicMorphology {
    fun gaussian(center: Float, width: Float, height: Float): Float {
        val d = (p - center) / width
        return height * kotlin.math.exp(-0.5f * d * d)
    }
"""
helper += """    val ventricularQrs = ventricularPhase?.let { center ->
        val mainPolarity = when {
            lead == "aVR" || lead == "V1" || lead == "V2" -> -1f
            lead in LATERAL_LEADS || lead == "I" || lead == "II" || lead == "III" || lead == "aVF" -> 1f
            else -> 0.72f
        }
        val widthMultiplier = fusion?.ectopicWidthMultiplier ?: 1.72f
        val ectopicContribution = fusion?.ectopicContribution ?: 1f
        val width = (qrsWidth * widthMultiplier).coerceIn(0.035f, 0.22f)
        gaussian(center - width * 0.62f, width * 0.78f, -0.22f * mainPolarity * ectopicContribution) +
            gaussian(center, width * 1.08f, 0.92f * mainPolarity * ectopicContribution) +
            gaussian(center + width * 0.78f, width * 0.86f, -0.34f * mainPolarity * ectopicContribution)
    } ?: 0f
    val atrialQrs = atrialPhase?.let { center ->
        val rAmp = when {
            lead == "aVR" -> -0.62f
            lead == "V1" || lead == "V2" -> 0.42f
            lead == "V5" || lead == "V6" || lead == "I" || lead == "aVL" -> 0.92f
            else -> 0.72f
        }
        gaussian(center - 0.018f, qrsWidth * 0.72f, -0.08f) +
            gaussian(center, qrsWidth * 0.88f, rAmp) +
            gaussian(center + 0.028f, qrsWidth * 0.82f, if (lead == "V1" || lead == "V2") -0.48f else -0.16f)
    } ?: 0f
    val atrialT = atrialPhase?.let { center ->
        gaussian((center + 0.22f).coerceAtMost(0.985f), (tWidth * 0.78f).coerceIn(0.018f, 0.09f),
            if (lead == "V1" || lead == "V2") 0.10f else -0.12f) * tLeadScale
    } ?: 0f
    val ventricularT = ventricularPhase?.let { center ->
        val qrsPolarity = when {
            lead == "aVR" || lead == "V1" || lead == "V2" -> -1f
            lead in LATERAL_LEADS || lead == "I" || lead == "II" || lead == "III" || lead == "aVF" -> 1f
            else -> 0.72f
        }
        gaussian((center + 0.205f).coerceAtMost(0.985f), (tWidth * 1.12f).coerceIn(0.025f, 0.15f),
            -0.20f * qrsPolarity) * tLeadScale
    } ?: 0f
    return EcgEctopicMorphology(atrialQrs, ventricularQrs, atrialT, ventricularT)
}
"""
helper_file = ROOT / "EcgEctopicMorphology.kt"
if helper_file.exists():
    raise SystemExit("EcgEctopicMorphology.kt already exists")
helper_file.write_text(helper)

qrs_call = """val atrialParasystoleQrsPhase = context.atrialParasystoleQrsPhase
val ectopicMorphology = ecgEctopicMorphology(
    p, lead, qrsWidth, tWidth, tLeadScale(lead),
    atrialParasystoleQrsPhase, ventricularParasystoleQrsPhase, fusionMorphology
)
val ventricularParasystoleQrs = ectopicMorphology.ventricularQrs
val atrialParasystoleQrs = ectopicMorphology.atrialQrs
"""
source = source[:t_start] + source[t_end:]
source = source[:qrs_start] + qrs_call + source[qrs_end:]
source = source.replace(
    "val repolarization = calciumAdjustedT * tLeadScale(lead) * specialTPolarity * pacedRepolarizationFactor\n",
    "val repolarization = calciumAdjustedT * tLeadScale(lead) * specialTPolarity * pacedRepolarizationFactor\n"
    "val atrialParasystoleT = ectopicMorphology.atrialT\n"
    "val ventricularParasystoleT = ectopicMorphology.ventricularT\n"
)
waveform.write_text(source)

gradle = Path("source-project/app/build.gradle.kts")
build = gradle.read_text()
if 'versionName = "1.1.247"' not in build or "versionCode = 357" not in build:
    raise SystemExit("Unexpected base version; expected 1.1.247/357")
gradle.write_text(build.replace("versionCode = 357", "versionCode = 358").replace(
    'versionName = "1.1.247"', 'versionName = "1.1.248"'
))
print("EcgWaveform.kt:", len(source.splitlines()), "lines")
print("EcgEctopicMorphology.kt:", len(helper.splitlines()), "lines")
