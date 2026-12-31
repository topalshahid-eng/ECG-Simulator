from pathlib import Path
import os

root = Path(os.environ.get("PROJECT_ROOT", ".")).resolve()
waveform = root / "app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt"
timing = root / "app/src/main/java/com/example/ecgsimulator/EcgRhythmTiming.kt"
test_file = root / "app/src/test/java/com/example/ecgsimulator/VentricularParasystoleTest.kt"
gradle = root / "app/build.gradle.kts"

t = timing.read_text(encoding="utf-8")
needle = """internal data class VentricularParasystoleTiming(
    val focusPhase: Float,
    val qrsPhase: Float?,
    val fusion: Boolean,
    val refractoryBlocked: Boolean
)
"""
assert needle in t and "VentricularParasystoleFusionMorphology" not in t
addition = needle + """
// Relative sinus and ectopic contributions depend on the separation of
// activation fronts. A later ectopic front contributes a broader QRS.
internal data class VentricularParasystoleFusionMorphology(
    val sinusContribution: Float,
    val ectopicContribution: Float,
    val ectopicWidthMultiplier: Float
)

internal fun ventricularParasystoleFusionMorphology(
    activationSeparation: Float
): VentricularParasystoleFusionMorphology {
    val progress = ((activationSeparation - 0.085f) / (0.22f - 0.085f))
        .coerceIn(0f, 1f)
    return VentricularParasystoleFusionMorphology(
        sinusContribution = 0.58f - 0.16f * progress,
        ectopicContribution = 0.68f + 0.16f * progress,
        ectopicWidthMultiplier = 1.55f + 0.30f * progress
    )
}
"""
t = t.replace(needle, addition)
timing.write_text(t, encoding="utf-8")

w = waveform.read_text(encoding="utf-8")
old = """val qrs = (primaryQrs + tachyBradySecondQrs) * blockEffect *
    (if (ventricularParasystoleFusion) 0.48f else 1f)
val ventricularParasystoleQrsPhase = context.ventricularParasystoleQrsPhase
val ventricularParasystoleQrs = ventricularParasystoleQrsPhase?.let { center ->
"""
new = """val ventricularParasystoleQrsPhase = context.ventricularParasystoleQrsPhase
val fusionMorphology = if (ventricularParasystoleFusion && ventricularParasystoleQrsPhase != null) {
    ventricularParasystoleFusionMorphology(2f * abs(ventricularParasystoleQrsPhase - qrsCenter))
} else null
val sinusQrsContribution = fusionMorphology?.sinusContribution ?: 1f
val qrs = (primaryQrs + tachyBradySecondQrs) * blockEffect * sinusQrsContribution
val ventricularParasystoleQrs = ventricularParasystoleQrsPhase?.let { center ->
"""
assert old in w
w = w.replace(old, new)
old2 = """    val width = (qrsWidth * if (ventricularParasystoleFusion) 1.85f else 1.72f).coerceIn(0.035f, 0.22f)
    gaussian(center - width * 0.62f, width * 0.78f, -0.22f * mainPolarity) +
        gaussian(center, width * 1.08f, 0.92f * mainPolarity) +
        gaussian(center + width * 0.78f, width * 0.86f, -0.34f * mainPolarity)
"""
new2 = """    val widthMultiplier = fusionMorphology?.ectopicWidthMultiplier ?: 1.72f
    val ectopicContribution = fusionMorphology?.ectopicContribution ?: 1f
    val width = (qrsWidth * widthMultiplier).coerceIn(0.035f, 0.22f)
    gaussian(center - width * 0.62f, width * 0.78f, -0.22f * mainPolarity * ectopicContribution) +
        gaussian(center, width * 1.08f, 0.92f * mainPolarity * ectopicContribution) +
        gaussian(center + width * 0.78f, width * 0.86f, -0.34f * mainPolarity * ectopicContribution)
"""
assert old2 in w
waveform.write_text(w.replace(old2, new2), encoding="utf-8")

test = test_file.read_text(encoding="utf-8").rstrip()
assert "fusionMorphologyChangesWithSinusEctopicActivationSeparation" not in test
assert test.endswith("}")
method = """
    @Test fun fusionMorphologyChangesWithSinusEctopicActivationSeparation() {
        val near = ventricularParasystoleFusionMorphology(0.10f)
        val late = ventricularParasystoleFusionMorphology(0.20f)
        assertTrue("Near-synchronous fusion should retain more sinus morphology",
            near.sinusContribution > late.sinusContribution)
        assertTrue("Later ectopic activation should contribute more ectopic morphology",
            near.ectopicContribution < late.ectopicContribution)
        assertTrue("Later ectopic activation should broaden the fused QRS component",
            near.ectopicWidthMultiplier < late.ectopicWidthMultiplier)

        val settings = applyScenarioSelection(EcgSettings(), 0, "Парасистолия желудочковая")
        val rr = 60_000f / settings.heartRate
        val fusionBeats = (0..40).mapNotNull { beat ->
            val timing = ventricularParasystoleTiming(beat, rr, 0.50f) ?: return@mapNotNull null
            if (!timing.fusion || timing.qrsPhase == null) return@mapNotNull null
            beat to (2f * kotlin.math.abs(timing.qrsPhase - 0.50f))
        }
        val selected = listOf(
            fusionBeats.minByOrNull { it.second }!!,
            fusionBeats.maxByOrNull { it.second }!!
        )
        val shapes = selected.map { (beat, _) ->
            val phase = ventricularParasystoleTiming(beat, rr, 0.50f)!!.qrsPhase!!
            (-100..100 step 5).map { offset ->
                ecgWave(phase + offset / rr, settings, "II", false, false, beat)
            }
        }
        val shapeDelta = shapes[0].zip(shapes[1]).maxOf { (a, b) -> kotlin.math.abs(a - b) }
        assertTrue("Rendered fusion shape should vary with activation timing; delta=$shapeDelta", shapeDelta > 0.025f)
    }
"""
test_file.write_text(test[:-1] + method + "\n}\n", encoding="utf-8")

g = gradle.read_text(encoding="utf-8")
assert 'versionCode = 324' in g and 'versionName = "1.1.214"' in g
g = g.replace('versionCode = 324', 'versionCode = 325').replace('versionName = "1.1.214"', 'versionName = "1.1.215"')
gradle.write_text(g, encoding="utf-8")
print("Added timing-weighted fusion morphology and rendered regression; version 1.1.215 / 325.")
