from pathlib import Path
import os

root = Path(os.environ.get("PROJECT_ROOT", ".")).resolve()
cache_path = root / "app/src/main/java/com/example/ecgsimulator/EcgWaveformCache.kt"
canvas_path = root / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
test_path = root / "app/src/test/java/com/example/ecgsimulator/EcgWaveformCacheTest.kt"

cache = cache_path.read_text()
needle = "    fun newFrameSampler(): FrameSampler = FrameSampler()\n"
insert = """    /**
     * Queue the profiles that are about to enter this trace's viewport. This
     * method only submits bounded background work; it never builds a profile
     * or waits on the caller (normally the Compose main thread).
     */
    fun prewarm(firstBeatNo: Int, beatCount: Int) {
        val count = beatCount.coerceIn(1, 16)
        for (offset in 0 until count) {
            val beatNo = firstBeatNo.toLong() + offset.toLong()
            if (beatNo > Int.MAX_VALUE.toLong()) break
            scheduleProfile(beatNo.toInt())
        }
    }

"""
if "fun prewarm(firstBeatNo: Int, beatCount: Int)" not in cache:
    if needle not in cache:
        raise SystemExit("Cache insertion point not found")
    cache = cache.replace(needle, insert + needle, 1)
    cache_path.write_text(cache)

canvas = canvas_path.read_text()
needle = '''    val waveformCache = remember(waveformSettingsKey, lead) {
        EcgWaveformCache(settings, lead, settings.rhythm in VT_RHYTHMS, settings.rhythm == "Фибрилляция предсердий")
    }
    // Keep one lightweight sampler per trace; it resolves each beat profile once per frame.
'''
insert = '''    val waveformCache = remember(waveformSettingsKey, lead) {
        EcgWaveformCache(settings, lead, settings.rhythm in VT_RHYTHMS, settings.rhythm == "Фибрилляция предсердий")
    }
    // Start warming the currently visible beat range as soon as a trace/cache
    // is composed. The calculation mirrors the Canvas timebase exactly:
    // offset / beatWidth = elapsedMs * bpm / 60000, independent of grid scale.
    // LaunchedEffect reads the high-frequency clock without subscribing the
    // whole composition to its frame-by-frame updates.
    LaunchedEffect(waveformCache) {
        val rate = if (isPacingScenario(settings)) settings.pacingRate
            else displayedHeartRate(settings.heartRate, settings.rhythm, settings.completeBlockVentricularRate)
        val safeRate = if (rate.isFinite()) rate.coerceIn(1f, 300f) else 60f
        val nowMs = simulationTimeMs.value.coerceAtLeast(0L).toDouble() +
            simulationTimeFractionMs.value.coerceIn(0f, 0.999999f).toDouble()
        val firstVisibleBeat = kotlin.math.floor(nowMs * safeRate.toDouble() / 60000.0)
            .toLong().coerceIn(0L, Int.MAX_VALUE.toLong()).toInt()
        waveformCache.prewarm(firstVisibleBeat, 8)
    }
    // Keep one lightweight sampler per trace; it resolves each beat profile once per frame.
'''
if "waveformCache.prewarm(firstVisibleBeat, 8)" not in canvas:
    if needle not in canvas:
        raise SystemExit("Canvas insertion point not found")
    canvas = canvas.replace(needle, insert, 1)
    canvas_path.write_text(canvas)

tests = test_path.read_text()
needle = "class EcgWaveformCacheTest {\n"
test = '''class EcgWaveformCacheTest {
    @Test
    fun prewarmBuildsRequestedVisibleBeatsOnBackgroundWorkers() {
        val settings = EcgSettings().normalized()
        val built = CountDownLatch(4)
        val cache = EcgWaveformCache(
            settings = settings,
            lead = "II",
            ventricularTachycardia = false,
            atrialFibrillation = false,
            onProfileBuilt = { if (it in 40..43) built.countDown() },
            profileBuilderForTest = { beatNo ->
                FloatArray(EcgWaveformCache.DEFAULT_SAMPLE_COUNT) { index ->
                    ecgWave(index.toFloat() / EcgWaveformCache.DEFAULT_SAMPLE_COUNT, settings, "II", false, false, beatNo)
                }
            }
        )

        cache.prewarm(40, 4)

        assertTrue("Visible profiles were not prepared asynchronously", built.await(5, TimeUnit.SECONDS))
        assertEquals(4, cache.cachedBeatCount)
        for (beatNo in 40..43) {
            val phase = 0.417f
            assertEquals(
                ecgWave(phase, settings, "II", false, false, beatNo),
                cache.sample(phase, beatNo),
                0.003f
            )
        }
    }

'''
if "prewarmBuildsRequestedVisibleBeatsOnBackgroundWorkers" not in tests:
    if needle not in tests:
        raise SystemExit("Test insertion point not found")
    tests = tests.replace(needle, test, 1)
    test_path.write_text(tests)
