import os
from pathlib import Path

root = Path(os.environ["PROJECT_ROOT"])
pkg = root / "app/src/main/java/com/example/ecgsimulator"
ep = pkg / "EcgEngine.kt"
up = pkg / "EcgUi.kt"
s = ep.read_text()

helper = """// Canonical ventricular activation timing shared by waveform, interval measurement and audio.
internal fun ventricularQrsPhase(settings: EcgSettings, beatNo: Int): Float? {
    if (settings.rhythm in setOf(EcgRhythmKeys.ASYSTOLE, EcgRhythmKeys.ASYSTOLE_WITH_P_WAVES,
            EcgRhythmKeys.VENTRICULAR_FIBRILLATION, EcgRhythmKeys.VENTRICULAR_FLUTTER) ||
        settings.finding == "Гиперкалиемия — синусоида") return null
    val pacing = isPacingScenario(settings)
    val rate = if (pacing) settings.pacingRate else displayedHeartRate(
        settings.heartRate, settings.rhythm, settings.completeBlockVentricularRate)
    if (!rate.isFinite() || rate <= 0f) return null
    val rr = 60000f / rate.coerceAtLeast(1f)
    val wenckebach = if (settings.rhythm == EcgRhythmKeys.MOBITZ_I)
        wenckebachConduction(beatNo, settings.pr) else null
    if (wenckebach?.conducted == false) return null
    if (settings.rhythm == EcgRhythmKeys.MOBITZ_II &&
        !mobitzIiConduction(beatNo, settings.pr).conducted) return null
    val pvc = when (settings.rhythm) {
        EcgRhythmKeys.VENTRICULAR_PREMATURE_BEAT -> Math.floorMod(beatNo, 5) == 3
        "Желудочковая бигеминия" -> Math.floorMod(beatNo, 2) == 1
        "Желудочковая тригеминия" -> Math.floorMod(beatNo, 3) == 2
        "Парные желудочковые экстрасистолы" -> Math.floorMod(beatNo, 4) in 1..2
        "Короткая серия ЖТ" -> Math.floorMod(beatNo, 5) in 1..3
        else -> false
    }
    val pac = settings.rhythm == EcgRhythmKeys.ATRIAL_PREMATURE_BEAT && Math.floorMod(beatNo, 5) == 3
    val offset = when (settings.rhythm) {
        "Мультифокальная предсердная тахикардия" -> listOf(-0.022f, 0.018f, 0f)[Math.floorMod(beatNo, 3)]
        "Миграция водителя ритма" -> listOf(-0.012f, 0.010f, 0f)[Math.floorMod(beatNo, 3)]
        else -> 0f
    }
    val independent = hasIndependentPacingSelection(settings)
    val mode = activePacingMode(settings)
    val dualScenario = settings.rhythm == EcgRhythmKeys.DUAL_CHAMBER_PACING || independent
    val fault = if (independent) settings.scenarioPacing.takeIf { it in PACING_FAULT_RHYTHMS } ?: settings.rhythm else settings.rhythm
    val ventricularPaced = settings.rhythm == EcgRhythmKeys.VENTRICULAR_PACING ||
        (dualScenario && mode in PACING_VENTRICULAR_MODES) || (independent && fault in PACING_FAULT_RHYTHMS)
    val dualPaced = dualScenario && mode in PACING_DUAL_MODES
    return when {
        dualPaced -> pacingQrsCenter(mode, true, settings.pacingAvDelay, rr)
        ventricularPaced -> 0.53f
        pvc -> 0.37f
        settings.rhythm == "Мультифокальная предсердная тахикардия" ||
            settings.rhythm == "Миграция водителя ритма" -> 0.50f + offset
        settings.rhythm == EcgRhythmKeys.MOBITZ_I ->
            (0.50f + ((wenckebach!!.prMs - settings.pr) / rr)).coerceIn(0.50f, 0.78f)
        pac -> 0.48f
        else -> 0.50f
    }
}

"""
if "internal fun ventricularQrsPhase(" not in s:
    marker = "internal fun displayedHeartRate(\n"
    if marker not in s: raise SystemExit("QRS helper insertion marker missing")
    s = s.replace(marker, helper + marker, 1)

# Replace only the center selector inside measureQrsPeakToPeak.
a = s.index("internal fun measureQrsPeakToPeak(")
b = s.index("    val wideMorphology =", a)
part = s[a:b]
start = part.index("    val center = when {")
end = part.index("\n\n", start)
part = part[:start] + "    val center = ventricularQrsPhase(settings, beatNo) ?: return null" + part[end:]
s = s[:a] + part + s[b:]

# Preserve the existing waveform suppression for dropped AV beats; use the
# canonical phase for every conducted beat.
a = s.index("internal fun ecgWave(")
b = s.index("    val pathologicalQ =", a)
part = s[a:b]
start = part.index("    val qrsCenter = when {")
end = part.index("\n    }", start) + len("\n    }")
part = part[:start] + "    val qrsCenter = ventricularQrsPhase(s, beatNo) ?: 0.50f" + part[end:]
s = s[:a] + part + s[b:]
ep.write_text(s)

u = up.read_text()
start = u.index("                val pacingMode = activePacingMode(settings)", u.index("Short monitor-style audio cue"))
end_marker = "                }"
# Find end of the old if block, immediately before the coroutine loop closes.
end = u.index("                }\n", u.index("                if (cycle != lastCycle && phase >= qrsCenter)", start)) + len("                }")
replacement = """                val beatNo = Math.floorMod(cycle, Int.MAX_VALUE.toLong()).toInt()
                val qrsPhase = ventricularQrsPhase(settings, beatNo)
                if (lastCycle == Long.MIN_VALUE) lastCycle = cycle
                if (cycle != lastCycle && qrsPhase != null && phase >= qrsPhase) {
                    runCatching { tone?.startTone(ToneGenerator.TONE_PROP_BEEP2, 85) }
                }
                if (cycle != lastCycle) lastCycle = cycle"""
u = u[:start] + replacement + u[end:]
up.write_text(u)

test = root / "app/src/test/java/com/example/ecgsimulator/VentricularQrsPhaseTest.kt"
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class VentricularQrsPhaseTest {
    @Test fun sinusUsesMidCycle() {
        assertEquals(0.50f, ventricularQrsPhase(EcgSettings(), 0)!!, 0f)
    }
    @Test fun pvcUsesBeatSpecificPhase() {
        val s = EcgSettings(rhythm = EcgRhythmKeys.VENTRICULAR_PREMATURE_BEAT)
        assertEquals(0.50f, ventricularQrsPhase(s, 2)!!, 0f)
        assertEquals(0.37f, ventricularQrsPhase(s, 3)!!, 0f)
    }
    @Test fun wenckebachDelaysConductedQrsAndOmitsDroppedBeat() {
        val s = EcgSettings(rhythm = EcgRhythmKeys.MOBITZ_I, heartRate = 60f, pr = 160f)
        assertEquals(0.545f, ventricularQrsPhase(s, 1)!!, 0.0001f)
        assertEquals(0.59f, ventricularQrsPhase(s, 2)!!, 0.0001f)
        assertNull(ventricularQrsPhase(s, 3))
    }
    @Test fun mobitzTwoDroppedBeatHasNoVentricularEvent() {
        val s = EcgSettings(rhythm = EcgRhythmKeys.MOBITZ_II)
        assertEquals(0.50f, ventricularQrsPhase(s, 0)!!, 0f)
        assertNull(ventricularQrsPhase(s, 1))
    }
    @Test fun variableAtrialFociRetainTheirBeatOffsets() {
        val s = EcgSettings(rhythm = "Мультифокальная предсердная тахикардия")
        assertEquals(0.478f, ventricularQrsPhase(s, 0)!!, 0.0001f)
        assertEquals(0.518f, ventricularQrsPhase(s, 1)!!, 0.0001f)
    }
    @Test fun sinusQrsPhaseRemainsStableAcrossClinicalRateRange() {
        for (rate in listOf(30f, 45f, 60f, 90f, 120f, 180f, 240f)) {
            val s = EcgSettings(heartRate = rate)
            assertEquals(0.50f, ventricularQrsPhase(s, 0)!!, 0f)
        }
    }
    @Test fun ventricularEctopyUsesExpectedBeatPattern() {
        val bigeminy = EcgSettings(rhythm = "Желудочковая бигеминия")
        assertEquals(0.50f, ventricularQrsPhase(bigeminy, 0)!!, 0f)
        assertEquals(0.37f, ventricularQrsPhase(bigeminy, 1)!!, 0f)
        val trigeminy = EcgSettings(rhythm = "Желудочковая тригеминия")
        assertEquals(0.50f, ventricularQrsPhase(trigeminy, 1)!!, 0f)
        assertEquals(0.37f, ventricularQrsPhase(trigeminy, 2)!!, 0f)
        val couplets = EcgSettings(rhythm = "Парные желудочковые экстрасистолы")
        assertEquals(0.37f, ventricularQrsPhase(couplets, 1)!!, 0f)
        assertEquals(0.37f, ventricularQrsPhase(couplets, 2)!!, 0f)
    }
    @Test fun noVentricularBeepEventIsProducedWithoutQrs() {
        for (rhythm in listOf(EcgRhythmKeys.ASYSTOLE, EcgRhythmKeys.ASYSTOLE_WITH_P_WAVES,
                EcgRhythmKeys.VENTRICULAR_FIBRILLATION, EcgRhythmKeys.VENTRICULAR_FLUTTER)) {
            assertNull(ventricularQrsPhase(EcgSettings(rhythm = rhythm), 0))
        }
        val hyperkalemia = EcgSettings(finding = "Гиперкалиемия — синусоида")
        assertNull(ventricularQrsPhase(hyperkalemia, 0))
    }
    @Test fun everyProducedQrsPhaseIsInsideItsRrCycle() {
        val settings = listOf(
            EcgSettings(),
            EcgSettings(rhythm = EcgRhythmKeys.VENTRICULAR_PREMATURE_BEAT),
            EcgSettings(rhythm = "Мультифокальная предсердная тахикардия"),
            EcgSettings(rhythm = "Миграция водителя ритма"),
            EcgSettings(rhythm = EcgRhythmKeys.VENTRICULAR_PACING)
        )
        for (s in settings) for (beat in 0..20) {
            val phase = ventricularQrsPhase(s, beat)
            if (phase != null) {
                assertEquals(true, phase >= 0f && phase < 1f)
            }
        }
    }
    @Test fun pacingAndNonQrsRhythmsAreHandled() {
        val s = EcgSettings(rhythm = EcgRhythmKeys.DUAL_CHAMBER_PACING, pacingMode = "DDD",
            pacingAvDelay = 150f, pacingRate = 75f)
        assertEquals(pacingQrsCenter("DDD", true, 150f, 800f), ventricularQrsPhase(s, 0)!!, 0f)
        assertNull(ventricularQrsPhase(EcgSettings(rhythm = EcgRhythmKeys.ASYSTOLE), 0))
    }
}
""")
print("Shared QRS event timing and regression tests applied.")
