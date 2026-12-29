from pathlib import Path

root = Path(__import__("os").environ["PROJECT_ROOT"])
target = root / "app/src/test/java/com/example/ecgsimulator/EcgWaveformCacheTest.kt"
source = target.read_text(encoding="utf-8")
marker = "\n}\n"
if "simultaneousCacheMissesScheduleOnlyOneProfileBuildPerBeat" not in source:
    test = r"""

    @Test
    fun simultaneousCacheMissesScheduleOnlyOneProfileBuildPerBeat() {
        val settings = EcgSettings().normalized()
        val builderCalls = java.util.concurrent.atomic.AtomicInteger(0)
        val buildStarted = CountDownLatch(1)
        val releaseBuild = CountDownLatch(1)
        val buildFinished = CountDownLatch(1)
        val cache = EcgWaveformCache(
            settings = settings,
            lead = "II",
            ventricularTachycardia = false,
            atrialFibrillation = false,
            sampleCount = 64,
            onProfileBuilt = { buildFinished.countDown() },
            profileBuilderForTest = {
                builderCalls.incrementAndGet()
                buildStarted.countDown()
                check(releaseBuild.await(5, TimeUnit.SECONDS))
                FloatArray(64) { index -> index.toFloat() }
            }
        )
        val callers = java.util.concurrent.Executors.newFixedThreadPool(12)
        val start = CountDownLatch(1)
        val phase = 0.4375f
        val expected = ecgWave(phase, settings, "II", false, false, 77)

        try {
            val results = (0 until 48).map {
                callers.submit<Float> {
                    check(start.await(5, TimeUnit.SECONDS))
                    cache.sample(phase, 77)
                }
            }
            start.countDown()
            assertTrue("No background profile build was started", buildStarted.await(5, TimeUnit.SECONDS))
            results.forEach { result ->
                assertEquals("A cache miss must return the exact requested waveform point", expected, result.get(5, TimeUnit.SECONDS), 0.00001f)
            }
            assertEquals("Concurrent misses must be coalesced per cache and beat", 1, builderCalls.get())
        } finally {
            releaseBuild.countDown()
            callers.shutdownNow()
            callers.awaitTermination(5, TimeUnit.SECONDS)
        }

        assertTrue("Background profile did not finish", buildFinished.await(5, TimeUnit.SECONDS))
        assertEquals(1, builderCalls.get())
        assertEquals(1, cache.cachedBeatCount)
    }
"""
    if source.count(marker) < 1:
        raise SystemExit("Could not locate final test class boundary")
    pos = source.rfind(marker)
    source = source[:pos] + test + source[pos:]
    target.write_text(source, encoding="utf-8")
    print("Added concurrent cache-miss regression test")
else:
    print("Concurrent cache-miss regression test already present")
