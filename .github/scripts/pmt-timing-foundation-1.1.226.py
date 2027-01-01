from pathlib import Path

root = Path("source-project")
timing = root / "app/src/main/java/com/example/ecgsimulator/EcgRhythmTiming.kt"
s = timing.read_text()
needle = "internal fun pacingQrsCenter(mode: String, dualScenario: Boolean, avDelayMs: Float, rrMs: Float): Float {"
assert needle in s and "internal data class PmtReentryTiming" not in s
addition = """// PMT re-entry: ventricular activation conducts retrogradely to the atrium;
// the DDD atrial channel tracks the retrograde P outside PVARP and schedules
// the next ventricular pace after the programmed AV delay.
internal data class PmtReentryTiming(
    val vaConductionMs: Float,
    val avDelayMs: Float,
    val cycleLengthMs: Float,
    val rateBpm: Float,
    val retrogradeAtrialPhase: Float,
    val ventricularQrsPhase: Float,
    val retrogradePBlockedByPvarp: Boolean
)

internal fun pmtReentryTiming(
    avDelayMs: Float,
    pvarpMs: Float,
    vaConductionMs: Float = 300f,
    ventricularQrsPhase: Float = 0.53f
): PmtReentryTiming? {
    if (!avDelayMs.isFinite() || !pvarpMs.isFinite() ||
        !vaConductionMs.isFinite() || !ventricularQrsPhase.isFinite()) return null
    val av = avDelayMs.coerceIn(80f, 300f)
    val va = vaConductionMs.coerceIn(100f, 450f)
    val pvarp = pvarpMs.coerceIn(150f, 400f)
    val cycle = va + av
    if (cycle <= 0f) return null
    return PmtReentryTiming(
        vaConductionMs = va,
        avDelayMs = av,
        cycleLengthMs = cycle,
        rateBpm = 60_000f / cycle,
        retrogradeAtrialPhase = (ventricularQrsPhase + va / cycle) % 1f,
        ventricularQrsPhase = ventricularQrsPhase.coerceIn(0f, 1f),
        retrogradePBlockedByPvarp = va < pvarp
    )
}

"""
timing.write_text(s.replace(needle, addition + needle, 1))

test = root / "app/src/test/java/com/example/ecgsimulator/PacingModesWaveformTest.kt"
s = test.read_text()
marker = "    @Test\n    fun exactPacingFaultSynonymsResolveToImplementedWaveformModes()"
assert marker in s and "pmtReentryTimingRequiresRetrogradePOutsidePvarpAndClosesTheLoop" not in s
method = """    @Test
    fun pmtReentryTimingRequiresRetrogradePOutsidePvarpAndClosesTheLoop() {
        val timing = pmtReentryTiming(avDelayMs = 150f, pvarpMs = 250f)!!
        assertEquals(450f, timing.cycleLengthMs, 0.001f)
        assertEquals(133.33333f, timing.rateBpm, 0.01f)
        assertTrue("Retrograde P should be trackable when VA exceeds PVARP", !timing.retrogradePBlockedByPvarp)
        val pTime = timing.retrogradeAtrialPhase * timing.cycleLengthMs
        val nextVTime = pTime + timing.avDelayMs
        assertEquals(timing.ventricularQrsPhase * timing.cycleLengthMs, nextVTime, 0.01f)

        val blocked = pmtReentryTiming(avDelayMs = 150f, pvarpMs = 350f)!!
        assertTrue("PVARP longer than VA conduction should block the retrograde P", blocked.retrogradePBlockedByPvarp)
        assertTrue("Invalid timing must be rejected", pmtReentryTiming(Float.NaN, 250f) == null)
    }

"""
test.write_text(s.replace(marker, method + marker, 1))

gradle = root / "app/build.gradle.kts"
g = gradle.read_text()
assert 'versionCode = 335' in g and 'versionName = "1.1.225"' in g
gradle.write_text(g.replace('versionCode = 335', 'versionCode = 336', 1).replace('versionName = "1.1.225"', 'versionName = "1.1.226"', 1))
(root / "RELEASE_NOTES_1.1.226.md").write_text("""# ECG Simulator 1.1.226 — PMT timing foundation

- Added an isolated pacemaker-mediated tachycardia re-entry timing model.
- Validates the VA-conduction / PVARP relationship and tracked AV-delay loop.
- PMT remains disabled in the scenario picker until full 12-lead waveform integration is verified.
- No existing pacing scenario behavior was changed.
""")
print("PMT timing foundation and regression test applied; PMT remains disabled.")
