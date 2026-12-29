from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
base = root / "app/src/main/java/com/example/ecgsimulator"
wave = base / "EcgWaveform.kt"
cache = base / "EcgWaveformCache.kt"
s = wave.read_text(encoding="utf-8")

signature = """// Pure synthetic ECG waveform synthesis; behavior intentionally unchanged.
internal fun ecgWave(p: Float, s: EcgSettings, lead: String, vt: Boolean, af: Boolean, beatNo: Int): Float {
"""
context = """// Immutable context for one lead and one cardiac cycle. Values in this context
// are independent of sample phase and are not recomputed for every Canvas sample.
internal class EcgBeatContext(
    val settings: EcgSettings,
    val lead: String,
    val ventricularTachycardia: Boolean,
    val atrialFibrillation: Boolean,
    val beatNo: Int
) {
    val isV1V2 = lead == "V1" || lead == "V2"
    val isInferior = lead == "II" || lead == "III" || lead == "aVF"
    val isLateral = lead == "I" || lead == "aVL" || lead == "V5" || lead == "V6"
    val isAnterior = lead in ANTERIOR_LEADS
    val isPosterior = lead in POSTERIOR_LEADS
    val isRightVentricular = lead in RIGHT_VENTRICULAR_LEADS
    val posteriorReciprocal = settings.finding == "ИМпST задний" && lead in PRECORDIAL_RECIPROCAL_LEADS
    val pvc = when (settings.rhythm) {
        EcgRhythmKeys.VENTRICULAR_PREMATURE_BEAT -> Math.floorMod(beatNo, 5) == 3
        "Желудочковая бигеминия" -> Math.floorMod(beatNo, 2) == 1
        "Желудочковая тригеминия" -> Math.floorMod(beatNo, 3) == 2
        "Парные желудочковые экстрасистолы" -> Math.floorMod(beatNo, 4) in 1..2
        "Короткая серия ЖТ" -> Math.floorMod(beatNo, 5) in 1..3
        else -> false
    }
    val pac = settings.rhythm == EcgRhythmKeys.ATRIAL_PREMATURE_BEAT && Math.floorMod(beatNo, 5) == 3
    val wenckebach = if (settings.rhythm == EcgRhythmKeys.MOBITZ_I) wenckebachConduction(beatNo, settings.pr) else null
    val mobitzI = wenckebach?.conducted == false
    val mobitzIIConduction = if (settings.rhythm == EcgRhythmKeys.MOBITZ_II) mobitzIiConduction(beatNo, settings.pr) else null
    val mobitzII = mobitzIIConduction?.conducted == false
    val completeBlock = settings.rhythm == EcgRhythmKeys.AV_BLOCK_III
    val hyperKModerate = settings.finding == "Гиперкалиемия — умеренная"
    val hyperKSevere = settings.finding == "Гиперкалиемия — выраженная"
    val hypoK = settings.finding == "Гипокалиемия"
    val hypoCa = settings.finding == "Гипокальциемия"
    val hyperCa = settings.finding == "Гиперкальциемия"
    val longQtPattern = settings.finding == "Синдром удлинённого QT"
    val shortQtPattern = settings.finding == "Синдром укороченного QT"
    val pacingScenario = isPacingScenario(settings)
    val pacingMode = activePacingMode(settings)
    val independentPacing = hasIndependentPacingSelection(settings)
}

// Preserve the legacy call contract. The cache uses the context overload directly.
internal fun ecgWave(p: Float, s: EcgSettings, lead: String, vt: Boolean, af: Boolean, beatNo: Int): Float =
    ecgWave(p, EcgBeatContext(s, lead, vt, af, beatNo))

// Pure synthetic ECG waveform synthesis; morphology and Float operation order unchanged.
internal fun ecgWave(p: Float, context: EcgBeatContext): Float {
    val s = context.settings
    val lead = context.lead
    val vt = context.ventricularTachycardia
    val af = context.atrialFibrillation
    val beatNo = context.beatNo
"""
if s.count(signature) != 1:
    raise SystemExit("Waveform entry point not found exactly once")
s = s.replace(signature, context, 1)

pairs = [
("""    val isV1V2 = lead == "V1" || lead == "V2"
    val isInferior = lead == "II" || lead == "III" || lead == "aVF"
    val isLateral = lead == "I" || lead == "aVL" || lead == "V5" || lead == "V6"
    val isAnterior = lead in ANTERIOR_LEADS
    val isPosterior = lead in POSTERIOR_LEADS
    val isRightVentricular = lead in RIGHT_VENTRICULAR_LEADS
    val posteriorReciprocal = s.finding == "ИМпST задний" && lead in PRECORDIAL_RECIPROCAL_LEADS
""", """    val isV1V2 = context.isV1V2
    val isInferior = context.isInferior
    val isLateral = context.isLateral
    val isAnterior = context.isAnterior
    val isPosterior = context.isPosterior
    val isRightVentricular = context.isRightVentricular
    val posteriorReciprocal = context.posteriorReciprocal
"""),
("""    val pvc = when (s.rhythm) {
        EcgRhythmKeys.VENTRICULAR_PREMATURE_BEAT -> Math.floorMod(beatNo, 5) == 3
        "Желудочковая бигеминия" -> Math.floorMod(beatNo, 2) == 1
        "Желудочковая тригеминия" -> Math.floorMod(beatNo, 3) == 2
        "Парные желудочковые экстрасистолы" -> Math.floorMod(beatNo, 4) in 1..2
        "Короткая серия ЖТ" -> Math.floorMod(beatNo, 5) in 1..3
        else -> false
    }
    val pac = s.rhythm == EcgRhythmKeys.ATRIAL_PREMATURE_BEAT && Math.floorMod(beatNo, 5) == 3
""", """    val pvc = context.pvc
    val pac = context.pac
"""),
("""    val wenckebach = if (s.rhythm == EcgRhythmKeys.MOBITZ_I) {
        wenckebachConduction(beatNo, s.pr)
    } else null
    val mobitzI = wenckebach?.conducted == false
    val mobitzIIConduction = if (s.rhythm == EcgRhythmKeys.MOBITZ_II) {
        mobitzIiConduction(beatNo, s.pr)
    } else null
    val mobitzII = mobitzIIConduction?.conducted == false
""", """    val wenckebach = context.wenckebach
    val mobitzI = context.mobitzI
    val mobitzIIConduction = context.mobitzIIConduction
    val mobitzII = context.mobitzII
"""),
("""    val completeBlock = s.rhythm == EcgRhythmKeys.AV_BLOCK_III
    val hyperKModerate = s.finding == "Гиперкалиемия — умеренная"
    val hyperKSevere = s.finding == "Гиперкалиемия — выраженная"
    val hypoK = s.finding == "Гипокалиемия"
    val hypoCa = s.finding == "Гипокальциемия"
    val hyperCa = s.finding == "Гиперкальциемия"
    val longQtPattern = s.finding == "Синдром удлинённого QT"
    val shortQtPattern = s.finding == "Синдром укороченного QT"
""", """    val completeBlock = context.completeBlock
    val hyperKModerate = context.hyperKModerate
    val hyperKSevere = context.hyperKSevere
    val hypoK = context.hypoK
    val hypoCa = context.hypoCa
    val hyperCa = context.hyperCa
    val longQtPattern = context.longQtPattern
    val shortQtPattern = context.shortQtPattern
"""),
("""    val pacingScenario = isPacingScenario(s)
    val pacingMode = activePacingMode(s)
    val independentPacing = hasIndependentPacingSelection(s)
""", """    val pacingScenario = context.pacingScenario
    val pacingMode = context.pacingMode
    val independentPacing = context.independentPacing
""")
]
for old, new in pairs:
    if s.count(old) != 1:
        raise SystemExit("Expected one matching beat-invariant block; refusing partial refactor")
    s = s.replace(old, new, 1)
wave.write_text(s, encoding="utf-8")

s = cache.read_text(encoding="utf-8")
old = """    private fun buildProfile(beatNo: Int): FloatArray {
        val result = FloatArray(sampleCount)
        // The caller has already converted the irregular AF cycle phase before
        // reaching this cache. Do not apply RR scaling a second time here.
        for (index in result.indices) {
            val phase = index.toFloat() / sampleCount
            result[index] = ecgWave(
                phase,
                settings,
                lead,
                ventricularTachycardia,
                atrialFibrillation,
                beatNo
            )
        }
        return result
    }
"""
new = """    private fun buildProfile(beatNo: Int): FloatArray {
        val result = FloatArray(sampleCount)
        // Construct lead-/beat-invariant state once for this profile, then reuse
        // it for every sample. The waveform formula and sample order are unchanged.
        val context = EcgBeatContext(settings, lead, ventricularTachycardia, atrialFibrillation, beatNo)
        // The caller has already converted the irregular AF cycle phase before
        // reaching this cache. Do not apply RR scaling a second time here.
        for (index in result.indices) {
            val phase = index.toFloat() / sampleCount
            result[index] = ecgWave(phase, context)
        }
        return result
    }
"""
if s.count(old) != 1:
    raise SystemExit("Cache buildProfile block not found exactly once")
cache.write_text(s.replace(old, new, 1), encoding="utf-8")
print("Created one immutable EcgBeatContext per cached lead/cycle.")
