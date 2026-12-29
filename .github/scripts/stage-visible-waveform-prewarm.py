from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
cache_path = root / "app/src/main/java/com/example/ecgsimulator/EcgWaveformCache.kt"
test_path = root / "app/src/test/java/com/example/ecgsimulator/EcgWaveformCacheTest.kt"

cache = cache_path.read_text(encoding="utf-8")
old = """    private val pending = ConcurrentHashMap.newKeySet<Int>()

    // Canvas samples many adjacent X positions"""
new = """    private val pending = ConcurrentHashMap.newKeySet<Int>()

    // Stage prewarming one beat at a time per lead. With 12 independent
    // canvases this puts each lead's first visible beat in the shared queue
    // before any one lead can occupy it with several future beats.
    private val prewarmLock = Any()
    private var prewarmNextBeat = 0
    private var prewarmRemaining = 0

    // Canvas samples many adjacent X positions"""
if "private val prewarmLock = Any()" not in cache:
    if old not in cache:
        raise SystemExit("Cache insertion point not found")
    cache = cache.replace(old, new, 1)

old = """    fun prewarm(firstBeatNo: Int, beatCount: Int) {
        val count = beatCount.coerceIn(1, 16)
        for (offset in 0 until count) {
            val beatNo = firstBeatNo.toLong() + offset.toLong()
            if (beatNo > Int.MAX_VALUE.toLong()) break
            scheduleProfile(beatNo.toInt())
        }
    }

    fun newFrameSampler(): FrameSampler = FrameSampler()
"""
new = """    fun prewarm(firstBeatNo: Int, beatCount: Int) {
        synchronized(prewarmLock) {
            prewarmNextBeat = firstBeatNo
            prewarmRemaining = beatCount.coerceIn(1, 16)
        }
        scheduleNextPrewarmBeat()
    }

    private fun scheduleNextPrewarmBeat() {
        while (true) {
            val nextBeat = synchronized(prewarmLock) {
                if (prewarmRemaining <= 0 || prewarmNextBeat < 0) {
                    null
                } else {
                    val next = prewarmNextBeat
                    prewarmRemaining--
                    if (prewarmNextBeat == Int.MAX_VALUE) prewarmRemaining = 0
                    else prewarmNextBeat++
                    next
                }
            } ?: return

            if (hasProfile(nextBeat)) continue
            scheduleProfile(nextBeat)
            // If a concurrent lookup published the same profile just before
            // scheduleProfile, continue the staged sequence instead of stalling.
            if (hasProfile(nextBeat)) continue
            // If it was already in-flight, its completion callback advances
            // this sequence. Otherwise the newly queued task does so.
            return
        }
    }

    fun newFrameSampler(): FrameSampler = FrameSampler()
"""
if "private fun scheduleNextPrewarmBeat()" not in cache:
    if old not in cache:
        raise SystemExit("prewarm function anchor not found")
    cache = cache.replace(old, new, 1)

old = """                    } else {
                        // Observability callbacks are not part of profile creation.
                        // A faulty observer must never turn a successful cache fill
                        // into a reported profile-build failure.
                        runCatching { onProfileBuilt?.invoke(beatNo) }
                    }
                }
"""
new = """                    } else {
                        // Observability callbacks are not part of profile creation.
                        // A faulty observer must never turn a successful cache fill
                        // into a reported profile-build failure.
                        runCatching { onProfileBuilt?.invoke(beatNo) }
                    }
                    // Advance only after this beat has finished, allowing all
                    // lead caches to queue their first visible beat first.
                    scheduleNextPrewarmBeat()
                }
"""
if "scheduleNextPrewarmBeat()\n                }" not in cache:
    if old not in cache:
        raise SystemExit("worker completion anchor not found")
    cache = cache.replace(old, new, 1)

cache_path.write_text(cache, encoding="utf-8")

tests = test_path.read_text(encoding="utf-8")
anchor = """    @Test
    fun prewarmDoesNotRebuildProfilesAlreadyInCache() {"""
test = """    @Test
    fun prewarmStagesFutureBeatsUntilTheCurrentBeatIsReady() {
        val firstStarted = CountDownLatch(1)
        val releaseFirst = CountDownLatch(1)
        val secondStarted = CountDownLatch(1)
        val allBuilt = CountDownLatch(4)
        val settings = EcgSettings().normalized()
        val cache = EcgWaveformCache(
            settings = settings,
            lead = "II",
            ventricularTachycardia = false,
            atrialFibrillation = false,
            sampleCount = 64,
            onProfileBuilt = { if (it in 40..43) allBuilt.countDown() },
            profileBuilderForTest = { beatNo ->
                if (beatNo == 40) {
                    firstStarted.countDown()
                    releaseFirst.await(5, TimeUnit.SECONDS)
                }
                if (beatNo == 41) secondStarted.countDown()
                FloatArray(64) { beatNo.toFloat() }
            }
        )

        try {
            cache.prewarm(40, 4)
            assertTrue("First visible beat was not queued", firstStarted.await(5, TimeUnit.SECONDS))
            assertFalse(
                "A future beat was queued before the first visible beat finished",
                secondStarted.await(200, TimeUnit.MILLISECONDS)
            )
        } finally {
            releaseFirst.countDown()
        }

        assertTrue("Staged prewarm did not finish all requested beats", allBuilt.await(5, TimeUnit.SECONDS))
        assertEquals(4, cache.cachedBeatCount)
    }

"""
if "fun prewarmStagesFutureBeatsUntilTheCurrentBeatIsReady()" not in tests:
    if anchor not in tests:
        raise SystemExit("Test insertion anchor not found")
    tests = tests.replace(anchor, test + anchor, 1)

test_path.write_text(tests, encoding="utf-8")
print("Applied staged per-lead prewarming and added a sequencing regression test.")
