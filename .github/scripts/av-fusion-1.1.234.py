from pathlib import Path
ROOT = Path("source-project")
def edit(rel, old, new, count=1):
    p = ROOT / rel
    s = p.read_text()
    n = s.count(old)
    if n != count:
        raise SystemExit(f"{rel}: expected {count} matches, found {n}: {old[:120]!r}")
    p.write_text(s.replace(old, new))

models = "app/src/main/java/com/example/ecgsimulator/EcgModels.kt"
edit(models, '"AV-диссоциация с захватом (capture beats)")', '"AV-диссоциация с захватом (capture beats)", "AV-диссоциация с синтезом (fusion beats)")')

adapters = "app/src/main/java/com/example/ecgsimulator/EcgScenarioEngineAdapters.kt"
edit(adapters, '"AV-диссоциация с захватом (capture beats)"\n        )', '"AV-диссоциация с захватом (capture beats)", "AV-диссоциация с синтезом (fusion beats)"\n        )')
edit(adapters, '"AV-диссоциация с захватом (capture beats)")', '"AV-диссоциация с захватом (capture beats)", "AV-диссоциация с синтезом (fusion beats)")')

timing = "app/src/main/java/com/example/ecgsimulator/EcgRhythmTiming.kt"
anchor = '''internal fun avDissociationCaptureQrsPhase(settings: EcgSettings, beatNo: Int): Float? {
    if (settings.effectiveConduction() != "AV-диссоциация с захватом (capture beats)") return null
    val ventricularRate = waveformCycleRate(settings).coerceIn(1f, 300f)
    val rrMs = 60_000f / ventricularRate
    val atrialRate = settings.completeBlockAtrialRate.coerceIn(40f, 180f)
    val pPhase = completeBlockAtrialPhase(beatNo, 0f, atrialRate, ventricularRate)
    val escapePhase = 0.50f
    val timeToEscapeMs = ((escapePhase - pPhase + 1f) % 1f) * rrMs
    val prMs = settings.pr.coerceIn(100f, 220f)
    if (timeToEscapeMs !in 100f..220f) return null
    return (pPhase + prMs / rrMs) % 1f
}'''
addition = anchor + '''

// A fusion beat occurs when conducted atrial activation and the ventricular
// escape wavefront reach the ventricles nearly together. The returned 0..1
// factor controls how much of the escape-focus morphology blends into the
// ordinary conducted complex; it is deliberately bounded and deterministic.
internal fun avDissociationFusionBlend(settings: EcgSettings, beatNo: Int): Float {
    if (settings.effectiveConduction() != "AV-диссоциация с синтезом (fusion beats)") return 0f
    val ventricularRate = waveformCycleRate(settings).coerceIn(1f, 300f)
    val rrMs = 60_000f / ventricularRate
    val atrialRate = settings.completeBlockAtrialRate.coerceIn(40f, 180f)
    val pPhase = completeBlockAtrialPhase(beatNo, 0f, atrialRate, ventricularRate)
    val conductedPhase = (pPhase + settings.pr.coerceIn(100f, 220f) / rrMs) % 1f
    val signedPhaseDelta = ((conductedPhase - 0.50f + 1.50f) % 1f) - 0.50f
    val separationMs = kotlin.math.abs(signedPhaseDelta) * rrMs
    return (1f - separationMs / 110f).coerceIn(0f, 1f)
}'''
edit(timing, anchor, addition)
wave = "app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt"
edit(wave, 'val qrs = (primaryQrs + tachyBradySecondQrs) * blockEffect * sinusQrsContribution',
'''// AV-dissociation fusion complexes combine the conducted morphology with a
// broader ventricular escape-focus component when both wavefronts coincide.
val avFusionBlend = avDissociationFusionBlend(s, beatNo)
val escapePolarity = when {
    lead == "aVR" || lead == "V1" || lead == "V2" -> -1f
    lead in LATERAL_LEADS || lead == "I" || lead == "II" || lead == "III" || lead == "aVF" -> 1f
    else -> 0.72f
}
val fusionEscapeQrs = gaussian(qrsCenter - 0.020f, qrsWidth * 1.35f, -0.12f * escapePolarity) +
    gaussian(qrsCenter, qrsWidth * 1.85f, 0.82f * escapePolarity) +
    gaussian(qrsCenter + 0.032f, qrsWidth * 1.55f, -0.26f * escapePolarity)
val fusionWeight = 0.42f * avFusionBlend
val qrs = ((primaryQrs * (1f - fusionWeight)) + (fusionEscapeQrs * fusionWeight) + tachyBradySecondQrs) * blockEffect * sinusQrsContribution''')
# The complete AV block detector and typed adapter must recognize the new distinct option.
edit(adapters, '"AV-диссоциация с захватом (capture beats)")', '"AV-диссоциация с захватом (capture beats)", "AV-диссоциация с синтезом (fusion beats)")')
edit(adapters, 'effectiveConduction() in setOf("Блокада ножки + AV-блокада III", "AV-диссоциация", "AV-диссоциация с захватом (capture beats)")',
     'effectiveConduction() in setOf("Блокада ножки + AV-блокада III", "AV-диссоциация", "AV-диссоциация с захватом (capture beats)", "AV-диссоциация с синтезом (fusion beats)")')
# Version bump
gradle = "app/build.gradle.kts"
edit(gradle, "versionCode = 343", "versionCode = 344")
edit(gradle, 'versionName = "1.1.233"', 'versionName = "1.1.234"')
test = ROOT / "app/src/test/java/com/example/ecgsimulator/AvDissociationFusionBeatTest.kt"
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class AvDissociationFusionBeatTest {
    private val label = "AV-диссоциация с синтезом (fusion beats)"

    @Test
    fun fusionIsScheduledOnlyWhenConductedAndEscapeWavefrontsNearlyCoincide() {
        val settings = EcgSettings(
            scenarioConduction = label,
            completeBlockAtrialRate = 75f,
            completeBlockVentricularRate = 40f,
            pr = 160f
        ).normalized()
        val blends = (0..39).map { avDissociationFusionBlend(settings, it) }
        assertTrue("Independent atrial and escape clocks should periodically create fusion", blends.any { it > 0f })
        assertTrue("Fusion should remain intermittent, not alter every beat", blends.any { it == 0f })
        assertTrue(blends.all { it in 0f..1f && it.isFinite() })
    }

    @Test
    fun fusionScenarioUsesIndependentAtrialAndVentricularRatesAndIsEnabled() {
        val option = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, label)!!
        val settings = applyScenarioSelection(EcgSettings(), 1, label).copy(
            completeBlockAtrialRate = 75f,
            completeBlockVentricularRate = 40f
        ).normalized()
        assertTrue(scenarioOptionHasWaveformSupport(option))
        assertEquals(label, settings.effectiveConduction())
        assertTrue(settings.hasCompleteAvBlock())
        assertEquals(40f, waveformCycleRate(settings), 0f)
    }

    @Test
    fun fusionWaveformIsFiniteAcrossAllLeadsAndDiffersOnFusionBeats() {
        val settings = EcgSettings(
            scenarioConduction = label,
            completeBlockAtrialRate = 75f,
            completeBlockVentricularRate = 40f,
            pr = 160f
        ).normalized()
        val ordinary = settings.copy(scenarioConduction = "AV-диссоциация")
        val fusionBeats = (0..39).filter { avDissociationFusionBlend(settings, it) > 0.2f }
        assertTrue(fusionBeats.isNotEmpty())
        var morphologyChanged = false
        for (lead in allLeads) {
            for (beat in 0..39) {
                for (phase in listOf(0.43f, 0.47f, 0.50f, 0.53f, 0.57f)) {
                    val value = ecgWave(phase, settings, lead, false, false, beat)
                    assertTrue("Non-finite fusion waveform in $lead beat $beat", value.isFinite())
                    if (beat in fusionBeats && kotlin.math.abs(value - ecgWave(phase, ordinary, lead, false, false, beat)) > 0.015f) {
                        morphologyChanged = true
                    }
                }
            }
        }
        assertTrue("Fusion beat must have a hybrid QRS morphology", morphologyChanged)
    }
}
""")
print("Applied AV-dissociation fusion waveform for 1.1.234")

# Re-trigger the dedicated 1.1.234 build after workflow registration.
