from pathlib import Path

root = Path(__import__("os").environ["PROJECT_ROOT"])
cache = root / "app/src/main/java/com/example/ecgsimulator/EcgWaveformCache.kt"
canvas = root / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
tests = root / "app/src/test/java/com/example/ecgsimulator/EcgWaveformCacheTest.kt"

s = cache.read_text()
old = """        fun sample(phase: Float, beatNo: Int): Float {
            if (!phase.isFinite()) return 0f
"""
new = """        // A sampler is retained by this trace, but its lookup decision is frame-local.
        // A profile that was missing in one frame may have completed on a worker
        // before the next frame; never retain a null result across frame boundaries.
        fun beginFrame() {
            profileResolved = false
        }

        fun sample(phase: Float, beatNo: Int): Float {
            if (!phase.isFinite()) return 0f
"""
if "fun beginFrame()" not in s:
    if old not in s: raise SystemExit("FrameSampler sample anchor missing")
    s = s.replace(old, new, 1)
cache.write_text(s)

s = canvas.read_text()
old = "    Canvas(cachedGridModifier) {\n        // Use the exact same adaptive grid unit"
new = "    Canvas(cachedGridModifier) {\n        waveformFrameSampler.beginFrame()\n        // Use the exact same adaptive grid unit"
if "waveformFrameSampler.beginFrame()" not in s:
    if old not in s: raise SystemExit("Canvas frame-start anchor missing")
    s = s.replace(old, new, 1)
canvas.write_text(s)

t = tests.read_text()
test = """
    @Test
    fun frameSamplerRechecksMissingProfileAtNextFrame() {
        val built = CountDownLatch(1)
        val settings = EcgSettings().normalized()
        val cache = EcgWaveformCache(
            settings = settings,
            lead = "II",
            ventricularTachycardia = false,
            atrialFibrillation = false,
            onProfileBuilt = { if (it == 9) built.countDown() },
            profileBuilderForTest = { FloatArray(EcgWaveformCache.DEFAULT_SAMPLE_COUNT) { 7f } }
        )
        val sampler = cache.newFrameSampler()
        val phase = 0.417f

        val coldValue = sampler.sample(phase, 9)
        assertTrue("Test profile unexpectedly used before worker completion", coldValue != 7f)
        assertTrue("Background profile did not finish", built.await(5, TimeUnit.SECONDS))

        sampler.beginFrame()
        assertEquals(7f, sampler.sample(phase, 9), 0.00001f)
    }

"""
if "frameSamplerRechecksMissingProfileAtNextFrame" not in t:
    marker = "    @Test\n    fun cacheRemainsBounded()"
    if marker not in t: raise SystemExit("test insertion marker missing")
    t = t.replace(marker, test + marker, 1)
tests.write_text(t)
print("FrameSampler now re-resolves cache misses at each Canvas frame; regression test added.")
