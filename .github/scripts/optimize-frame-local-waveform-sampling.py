from pathlib import Path

root = Path(__import__("os").environ["PROJECT_ROOT"])
cache = root / "app/src/main/java/com/example/ecgsimulator/EcgWaveformCache.kt"
canvas = root / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
tests = root / "app/src/test/java/com/example/ecgsimulator/EcgWaveformCacheTest.kt"

s = cache.read_text()
anchor = "    private fun interpolate(profile: FloatArray, phase: Float): Float {"
if "inner class FrameSampler" not in s:
    block = """    /**
     * Reused by one Canvas trace across frames. The draw loop visits pixels in
     * increasing X order, so many adjacent samples belong to the same beat.
     * Resolve the cache profile once per beat instead of repeating volatile
     * reads and synchronized map lookups for every pixel.
     */
    inner class FrameSampler {
        private var currentBeatNo = Int.MIN_VALUE
        private var currentProfile: FloatArray? = null
        private var profileResolved = false

        fun sample(phase: Float, beatNo: Int): Float {
            if (!phase.isFinite()) return 0f
            val safePhase = phase.coerceIn(0f, 0.99999994f)
            if (!profileResolved || currentBeatNo != beatNo) {
                currentBeatNo = beatNo
                currentProfile = findProfile(beatNo)
                profileResolved = true
            }
            val profile = currentProfile
            return if (profile == null) {
                scheduleProfile(beatNo)
                ecgWave(safePhase, settings, lead, ventricularTachycardia, atrialFibrillation, beatNo)
            } else {
                interpolate(profile, safePhase)
            }
        }
    }

    fun newFrameSampler(): FrameSampler = FrameSampler()

    private fun findProfile(beatNo: Int): FloatArray? {
        val snapshot = fastPath
        return if (snapshot?.beatNo == beatNo) snapshot.profile
        else synchronized(profiles) { profiles[beatNo] }?.also {
            fastPath = FastPath(beatNo, it)
        }
    }

"""
    if anchor not in s: raise SystemExit("cache insertion anchor missing")
    s = s.replace(anchor, block + anchor, 1)
cache.write_text(s)

s = canvas.read_text()
s = s.replace(
    "    val waveformCache = remember(waveformSettingsKey, lead) {\n        EcgWaveformCache(settings, lead, settings.rhythm in VT_RHYTHMS, settings.rhythm == \"Фибрилляция предсердий\")\n    }",
    "    val waveformCache = remember(waveformSettingsKey, lead) {\n        EcgWaveformCache(settings, lead, settings.rhythm in VT_RHYTHMS, settings.rhythm == \"Фибрилляция предсердий\")\n    }\n    // Keep one lightweight sampler per trace; it resolves each beat profile once per frame.\n    val waveformFrameSampler = remember(waveformCache) { waveformCache.newFrameSampler() }"
)
if "waveformFrameSampler" not in s: raise SystemExit("canvas cache anchor missing")
s = s.replace("        path.reset()", "        path.rewind()", 1)
s = s.replace("            val wholeBeat = kotlin.math.floor(t)\n            var beatNo = wholeBeat.toInt()\n            var p = (t - wholeBeat).toFloat()", "            // t is non-negative: offset and px are both clamped non-negative.\n            val beatNoFloor = t.toInt()\n            var beatNo = beatNoFloor\n            var p = (t - beatNoFloor.toDouble()).toFloat()", 1)
s = s.replace("            val signal = waveformCache.sample(p, beatNo)", "            val signal = waveformFrameSampler.sample(p, beatNo)", 1)
s = s.replace("        calibrationPath.reset()", "        calibrationPath.rewind()", 1)
canvas.write_text(s)

t = tests.read_text()
if "frameSamplerMatchesOriginalAcrossBeatTransitions" not in t:
    insert = """
    @Test
    fun frameSamplerMatchesOriginalAcrossBeatTransitions() {
        val settings = EcgSettings(rhythm = "Полиморфная ЖТ (torsades)").normalized()
        val cache = EcgWaveformCache(settings, "II", true, false)
        for (beat in 0..3) cache.prepareBeatForTest(beat)
        val sampler = cache.newFrameSampler()
        for (beat in 0..3) {
            for (phase in listOf(0f, 0.017f, 0.21f, 0.5f, 0.83f, 0.999f)) {
                assertEquals(
                    ecgWave(phase, settings, "II", true, false, beat),
                    sampler.sample(phase, beat),
                    0.003f
                )
            }
        }
    }

"""
    marker = "    @Test\n    fun cacheRemainsBounded()"
    if marker not in t: raise SystemExit("test insertion anchor missing")
    t = t.replace(marker, insert + marker, 1)
tests.write_text(t)
print("Frame-local waveform sampler, Path.rewind(), nonnegative beat conversion, and regression test applied.")
