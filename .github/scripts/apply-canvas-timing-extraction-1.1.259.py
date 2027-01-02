from pathlib import Path

ROOT = Path("source-project")
BASE = ROOT / "app/src/main/java/com/example/ecgsimulator"
TESTS = ROOT / "app/src/test/java/com/example/ecgsimulator"
BUILD = ROOT / "app/build.gradle.kts"

canvas = BASE / "EcgTraceCanvas.kt"
source = canvas.read_text()
anchor = """    // Gain and paper speed affect drawing geometry, not the synthesized beat profile.
"""
if source.count(anchor) != 1:
    raise SystemExit("Expected unique waveform settings anchor")
source = source.replace(anchor, """    val traceBeatPattern = remember(settings.rhythm) { ecgTraceBeatPattern(settings.rhythm) }
""" + anchor, 1)

start = source.index("        // Resolve the repeating ectopy timing helpers once per frame")
end_marker = """        // Keep waveform sampling dense on phones, but cap the number of path
"""
end = source.index(end_marker, start)
source = source[:start] + """        // Beat timing is resolved by pure file-level functions. This avoids
        // creating captured local functions in the per-frame Canvas draw scope.
""" + source[end:]

source = source.replace(
    "val firstRequiredBeat = resolveBeatNumber((offset + currentFrontX.toDouble()) / safeBeatWidth)",
    "val firstRequiredBeat = resolveEcgTraceBeatNumber((offset + currentFrontX.toDouble()) / safeBeatWidth, traceBeatPattern)"
)
source = source.replace(
    "val visibleLastRequiredBeat = resolveBeatNumber((offset + canvasWidth.toDouble()) / safeBeatWidth)",
    "val visibleLastRequiredBeat = resolveEcgTraceBeatNumber((offset + canvasWidth.toDouble()) / safeBeatWidth, traceBeatPattern)"
)
source = source.replace(
    "var start = beatStart(beatNo).toDouble()",
    "var start = ecgTraceBeatStart(beatNo, traceBeatPattern).toDouble()"
)
source = source.replace(
    "start = beatStart(beatNo).toDouble()",
    "start = ecgTraceBeatStart(beatNo, traceBeatPattern).toDouble()"
)
source = source.replace(
    "start + cycleLength(beatNo).toDouble()",
    "start + ecgTraceCycleLength(beatNo, traceBeatPattern).toDouble()"
)
source = source.replace(
    "start += cycleLength(beatNo).toDouble()",
    "start += ecgTraceCycleLength(beatNo, traceBeatPattern).toDouble()"
)
source = source.replace(
    "(t - start) / cycleLength(beatNo).toDouble()",
    "(t - start) / ecgTraceCycleLength(beatNo, traceBeatPattern).toDouble()"
)
if "fun cycleLength(" in source or "fun beatStart(" in source or "fun resolveBeatNumber(" in source:
    raise SystemExit("Local timing functions remain in Canvas")
if "beatStart(" in source or "cycleLength(" in source or "resolveBeatNumber(" in source:
    raise SystemExit("Old local timing function call remains in Canvas")
canvas.write_text(source)

timing = BASE / "EcgTraceBeatTiming.kt"
if timing.exists():
    raise SystemExit("EcgTraceBeatTiming.kt already exists")
timing.write_text("""package com.example.ecgsimulator

internal enum class EcgTraceBeatPattern {
    REGULAR,
    RESPIRATORY_SINUS_ARRHYTHMIA,
    PVC,
    PAC,
    BIGEMINY,
    TRIGEMINY,
    COUPLET,
    SHORT_VT
}

internal fun ecgTraceBeatPattern(rhythm: String): EcgTraceBeatPattern = when (rhythm) {
    "Синусовая аритмия (дыхательная)" -> EcgTraceBeatPattern.RESPIRATORY_SINUS_ARRHYTHMIA
    "Желудочковая экстрасистолия" -> EcgTraceBeatPattern.PVC
    "Предсердная экстрасистолия" -> EcgTraceBeatPattern.PAC
    "Желудочковая бигеминия" -> EcgTraceBeatPattern.BIGEMINY
    "Желудочковая тригеминия" -> EcgTraceBeatPattern.TRIGEMINY
    "Парные желудочковые экстрасистолы" -> EcgTraceBeatPattern.COUPLET
    "Короткая серия ЖТ" -> EcgTraceBeatPattern.SHORT_VT
    else -> EcgTraceBeatPattern.REGULAR
}

internal fun ecgTraceCycleLength(index: Int, pattern: EcgTraceBeatPattern): Float =
    when (pattern) {
        EcgTraceBeatPattern.RESPIRATORY_SINUS_ARRHYTHMIA ->
            respiratorySinusArrhythmiaCycleLength(index)
        EcgTraceBeatPattern.BIGEMINY ->
            if (Math.floorMod(index, 2) == 0) 0.72f else 1.28f
        EcgTraceBeatPattern.TRIGEMINY -> when (Math.floorMod(index, 3)) {
            1 -> 0.72f
            2 -> 1.28f
            else -> 1f
        }
        EcgTraceBeatPattern.COUPLET -> when (Math.floorMod(index, 4)) {
            0, 1 -> 0.72f
            2 -> 1.56f
            else -> 1f
        }
        EcgTraceBeatPattern.SHORT_VT -> when (Math.floorMod(index, 5)) {
            0, 1, 2 -> 0.72f
            3 -> 1.84f
            else -> 1f
        }
        else -> when (Math.floorMod(index, 5)) {
            3 -> 0.72f
            4 -> if (pattern == EcgTraceBeatPattern.PAC) 1.03f else 1.28f
            else -> 1f
        }
    }

internal fun ecgTraceBeatStart(index: Int, pattern: EcgTraceBeatPattern): Float {
    val n = index.coerceAtLeast(0)
    return when (pattern) {
        EcgTraceBeatPattern.RESPIRATORY_SINUS_ARRHYTHMIA ->
            respiratorySinusArrhythmiaBeatStart(n).toFloat()
        EcgTraceBeatPattern.BIGEMINY ->
            (n / 2) * 2f + if (n % 2 == 1) 0.72f else 0f
        EcgTraceBeatPattern.TRIGEMINY ->
            (n / 3) * 3f + when (n % 3) { 1 -> 1f; 2 -> 1.72f; else -> 0f }
        EcgTraceBeatPattern.COUPLET ->
            (n / 4) * 4f + when (n % 4) { 1 -> 0.72f; 2 -> 1.44f; 3 -> 3f; else -> 0f }
        EcgTraceBeatPattern.SHORT_VT ->
            (n / 5) * 5f + when (n % 5) { 1 -> 0.72f; 2 -> 1.44f; 3 -> 2.16f; 4 -> 4f; else -> 0f }
        else -> {
            val finalCycle = if (pattern == EcgTraceBeatPattern.PAC) 1.03f else 1.28f
            val groupLength = 3.72f + finalCycle
            (n / 5) * groupLength + when (n % 5) {
                1 -> 1f
                2 -> 2f
                3 -> 3f
                4 -> 3.72f
                else -> 0f
            }
        }
    }
}

internal fun resolveEcgTraceBeatNumber(
    time: Double,
    pattern: EcgTraceBeatPattern
): Int {
    var beatNo = time.toInt().coerceAtLeast(0)
    if (pattern == EcgTraceBeatPattern.RESPIRATORY_SINUS_ARRHYTHMIA) {
        return respiratorySinusArrhythmiaPosition(time).beatNo
    }
    val hasVariableEctopyTiming = when (pattern) {
        EcgTraceBeatPattern.PVC,
        EcgTraceBeatPattern.PAC,
        EcgTraceBeatPattern.BIGEMINY,
        EcgTraceBeatPattern.TRIGEMINY,
        EcgTraceBeatPattern.COUPLET,
        EcgTraceBeatPattern.SHORT_VT -> true
        else -> false
    }
    if (!hasVariableEctopyTiming) return beatNo

    var start = ecgTraceBeatStart(beatNo, pattern).toDouble()
    while (time < start && beatNo > 0) {
        beatNo--
        start = ecgTraceBeatStart(beatNo, pattern).toDouble()
    }
    while (time >= start + ecgTraceCycleLength(beatNo, pattern).toDouble()) {
        start += ecgTraceCycleLength(beatNo, pattern).toDouble()
        beatNo++
    }
    return beatNo
}
""")

test = TESTS / "EcgTraceBeatTimingTest.kt"
if test.exists():
    raise SystemExit("EcgTraceBeatTimingTest.kt already exists")
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Test

class EcgTraceBeatTimingTest {
    @Test
    fun bigeminyUsesPrematureAndCompensatoryCycles() {
        val p = EcgTraceBeatPattern.BIGEMINY
        assertEquals(0.72f, ecgTraceCycleLength(0, p), 0.0001f)
        assertEquals(1.28f, ecgTraceCycleLength(1, p), 0.0001f)
        assertEquals(0.72f, ecgTraceBeatStart(1, p), 0.0001f)
        assertEquals(2.0f, ecgTraceBeatStart(2, p), 0.0001f)
    }

    @Test
    fun trigeminyUsesThreeBeatCycle() {
        val p = EcgTraceBeatPattern.TRIGEMINY
        assertEquals(1f, ecgTraceCycleLength(0, p), 0.0001f)
        assertEquals(0.72f, ecgTraceCycleLength(1, p), 0.0001f)
        assertEquals(1.28f, ecgTraceCycleLength(2, p), 0.0001f)
        assertEquals(1.72f, ecgTraceBeatStart(2, p), 0.0001f)
    }

    @Test
    fun coupletsAndShortVtKeepTheirGroupBoundaries() {
        val couplet = EcgTraceBeatPattern.COUPLET
        assertEquals(1.44f, ecgTraceBeatStart(2, couplet), 0.0001f)
        assertEquals(3f, ecgTraceBeatStart(3, couplet), 0.0001f)
        val shortVt = EcgTraceBeatPattern.SHORT_VT
        assertEquals(2.16f, ecgTraceBeatStart(3, shortVt), 0.0001f)
        assertEquals(4f, ecgTraceBeatStart(4, shortVt), 0.0001f)
    }

    @Test
    fun pacAndPvcKeepDifferentCompensatoryIntervals() {
        assertEquals(1.03f, ecgTraceCycleLength(4, EcgTraceBeatPattern.PAC), 0.0001f)
        assertEquals(1.28f, ecgTraceCycleLength(4, EcgTraceBeatPattern.PVC), 0.0001f)
        assertEquals(4.75f, ecgTraceBeatStart(5, EcgTraceBeatPattern.PAC), 0.0001f)
        assertEquals(5f, ecgTraceBeatStart(5, EcgTraceBeatPattern.PVC), 0.0001f)
    }

    @Test
    fun resolverMapsCoordinatesToPrematureBeatIndices() {
        val p = EcgTraceBeatPattern.BIGEMINY
        assertEquals(0, resolveEcgTraceBeatNumber(0.71, p))
        assertEquals(1, resolveEcgTraceBeatNumber(0.721, p))
        assertEquals(1, resolveEcgTraceBeatNumber(1.99, p))
        assertEquals(2, resolveEcgTraceBeatNumber(2.0, p))
    }

    @Test
    fun regularRhythmDoesNotAcquireEctopyOffsets() {
        val p = EcgTraceBeatPattern.REGULAR
        assertEquals(2, resolveEcgTraceBeatNumber(2.4, p))
        assertEquals(1f, ecgTraceCycleLength(0, p), 0.0001f)
    }
}
""")

build = BUILD.read_text()
if 'versionCode = 368' not in build or 'versionName = "1.1.258"' not in build:
    raise SystemExit("Expected source version 1.1.258/368")
BUILD.write_text(build.replace("versionCode = 368", "versionCode = 369", 1).replace(
    'versionName = "1.1.258"', 'versionName = "1.1.259"', 1
))
print("Extracted Canvas beat timing helpers and added six regression tests; version 1.1.259/369.")
