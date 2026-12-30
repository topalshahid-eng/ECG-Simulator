from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
base = root / "app/src/main/java/com/example/ecgsimulator"
wave = base / "EcgWaveform.kt"
s = wave.read_text(encoding="utf-8")
start = s.index("internal class EcgBeatContext(")
end = s.index("// Preserve the legacy call contract.", start)

replacement = """// Shared immutable state for one cardiac cycle. All 12 lead caches request
// the same instance, so rhythm/conduction decisions are computed only once.
internal class EcgCardiacCycleContext(
    val settings: EcgSettings,
    val ventricularTachycardia: Boolean,
    val atrialFibrillation: Boolean,
    val beatNo: Int
) {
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

// Small bounded LRU: the same cardiac-cycle context is shared by every lead,
// while old settings/beat combinations are evicted as the simulation advances.
internal object EcgCardiacCycleContextCache {
    const val MAX_CONTEXTS = 128
    private data class Key(
        val settings: EcgSettings,
        val ventricularTachycardia: Boolean,
        val atrialFibrillation: Boolean,
        val beatNo: Int
    )
    private val entries = object : LinkedHashMap<Key, EcgCardiacCycleContext>(MAX_CONTEXTS, 0.75f, true) {
        override fun removeEldestEntry(eldest: MutableMap.MutableEntry<Key, EcgCardiacCycleContext>?): Boolean =
            size > MAX_CONTEXTS
    }

    @Synchronized
    fun get(settings: EcgSettings, vt: Boolean, af: Boolean, beatNo: Int): EcgCardiacCycleContext {
        val key = Key(settings, vt, af, beatNo)
        return entries[key] ?: EcgCardiacCycleContext(settings, vt, af, beatNo).also { entries[key] = it }
    }

    @Synchronized
    internal fun clearForTest() = entries.clear()

    @get:Synchronized
    internal val sizeForTest: Int get() = entries.size
}

// Lead-specific projection state points at the shared cardiac-cycle context.
internal class EcgBeatContext(
    val cycle: EcgCardiacCycleContext,
    val lead: String
) {
    constructor(settings: EcgSettings, lead: String, vt: Boolean, af: Boolean, beatNo: Int) :
        this(EcgCardiacCycleContextCache.get(settings, vt, af, beatNo), lead)

    val settings get() = cycle.settings
    val ventricularTachycardia get() = cycle.ventricularTachycardia
    val atrialFibrillation get() = cycle.atrialFibrillation
    val beatNo get() = cycle.beatNo
    val isV1V2 = lead == "V1" || lead == "V2"
    val isInferior = lead == "II" || lead == "III" || lead == "aVF"
    val isLateral = lead == "I" || lead == "aVL" || lead == "V5" || lead == "V6"
    val isAnterior = lead in ANTERIOR_LEADS
    val isPosterior = lead in POSTERIOR_LEADS
    val isRightVentricular = lead in RIGHT_VENTRICULAR_LEADS
    val posteriorReciprocal = settings.finding == "ИМпST задний" && lead in PRECORDIAL_RECIPROCAL_LEADS
    val pvc get() = cycle.pvc
    val pac get() = cycle.pac
    val wenckebach get() = cycle.wenckebach
    val mobitzI get() = cycle.mobitzI
    val mobitzIIConduction get() = cycle.mobitzIIConduction
    val mobitzII get() = cycle.mobitzII
    val completeBlock get() = cycle.completeBlock
    val hyperKModerate get() = cycle.hyperKModerate
    val hyperKSevere get() = cycle.hyperKSevere
    val hypoK get() = cycle.hypoK
    val hypoCa get() = cycle.hypoCa
    val hyperCa get() = cycle.hyperCa
    val longQtPattern get() = cycle.longQtPattern
    val shortQtPattern get() = cycle.shortQtPattern
    val pacingScenario get() = cycle.pacingScenario
    val pacingMode get() = cycle.pacingMode
    val independentPacing get() = cycle.independentPacing
}

"""
s = s[:start] + replacement + s[end:]
wave.write_text(s, encoding="utf-8")

test = base.parent.parent.parent.parent / "test/java/com/example/ecgsimulator/EcgBeatContextTest.kt"
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotSame
import org.junit.Assert.assertSame
import org.junit.Test

class EcgBeatContextTest {
    @Test
    fun allLeadsReuseOneCardiacCycleContext() {
        EcgCardiacCycleContextCache.clearForTest()
        val settings = EcgSettings().normalized()
        val leads = standardLeads.map { lead ->
            EcgBeatContext(settings, lead, false, false, 42)
        }
        val first = leads.first().cycle
        leads.forEach { context -> assertSame(first, context.cycle) }
        assertEquals(1, EcgCardiacCycleContextCache.sizeForTest)
    }

    @Test
    fun cardiacCycleContextChangesWhenBeatOrWaveformSettingsChange() {
        EcgCardiacCycleContextCache.clearForTest()
        val settings = EcgSettings().normalized()
        val first = EcgBeatContext(settings, "II", false, false, 42).cycle
        val nextBeat = EcgBeatContext(settings, "V1", false, false, 43).cycle
        val changedRate = EcgBeatContext(settings.copy(heartRate = 100f), "V2", false, false, 42).cycle
        assertNotSame(first, nextBeat)
        assertNotSame(first, changedRate)
    }

    @Test
    fun cardiacCycleContextCacheRemainsBounded() {
        EcgCardiacCycleContextCache.clearForTest()
        val settings = EcgSettings().normalized()
        for (beat in 0..(EcgCardiacCycleContextCache.MAX_CONTEXTS + 20)) {
            EcgBeatContext(settings, "II", false, false, beat)
        }
        assertEquals(EcgCardiacCycleContextCache.MAX_CONTEXTS, EcgCardiacCycleContextCache.sizeForTest)
    }
}
""", encoding="utf-8")
print("Shared one cardiac-cycle context across all lead-specific contexts; added identity and LRU tests.")
