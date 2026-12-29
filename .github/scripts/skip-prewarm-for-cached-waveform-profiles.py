from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
cache_path = root / "app/src/main/java/com/example/ecgsimulator/EcgWaveformCache.kt"
test_path = root / "app/src/test/java/com/example/ecgsimulator/EcgWaveformCacheTest.kt"

cache = cache_path.read_text(encoding="utf-8")
old = """    private fun scheduleProfile(beatNo: Int) {
        if (!pending.add(beatNo)) return
        try {"""
new = """    private fun hasProfile(beatNo: Int): Boolean {
        val snapshot = fastPath
        return snapshot?.beatNo == beatNo ||
            synchronized(profiles) { profiles.containsKey(beatNo) }
    }

    private fun scheduleProfile(beatNo: Int) {
        // Prewarm and frame sampling can request the same beat repeatedly.
        // Do not spend a worker rebuilding an immutable profile already cached.
        if (hasProfile(beatNo)) return
        if (!pending.add(beatNo)) return
        // Close the race where another worker publishes the profile between
        // the first cache check and acquiring the in-flight marker.
        if (hasProfile(beatNo)) {
            pending.remove(beatNo)
            return
        }
        try {"""
if "private fun hasProfile(beatNo: Int)" not in cache:
    if old not in cache:
        raise SystemExit("Could not find scheduleProfile insertion point; source was not changed.")
    cache = cache.replace(old, new, 1)
    cache_path.write_text(cache, encoding="utf-8")

tests = test_path.read_text(encoding="utf-8")
anchor = """    @Test
    fun lookupMatchesOriginalWaveformAtGridSamples() {"""
test = """    @Test
    fun prewarmDoesNotRebuildProfilesAlreadyInCache() {
        val duplicateBuildStarted = CountDownLatch(1)
        val builderCalls = java.util.concurrent.atomic.AtomicInteger(0)
        val settings = EcgSettings().normalized()
        val cache = EcgWaveformCache(
            settings = settings,
            lead = "II",
            ventricularTachycardia = false,
            atrialFibrillation = false,
            sampleCount = 64,
            profileBuilderForTest = {
                if (builderCalls.incrementAndGet() > 1) duplicateBuildStarted.countDown()
                FloatArray(64) { index -> index.toFloat() }
            }
        )

        // Install a complete profile synchronously, then request it again
        // through the same prewarm path used during display setup.
        cache.prepareBeatForTest(8)
        cache.prewarm(8, 1)

        assertFalse(
            "Prewarm queued a duplicate build for an already cached beat",
            duplicateBuildStarted.await(250, TimeUnit.MILLISECONDS)
        )
        assertEquals("A cached profile must not be rebuilt", 0, builderCalls.get())
        assertEquals(1, cache.cachedBeatCount)
    }

"""
if "fun prewarmDoesNotRebuildProfilesAlreadyInCache()" not in tests:
    if anchor not in tests:
        raise SystemExit("Could not find test insertion point; test file was not changed.")
    tests = tests.replace(anchor, test + anchor, 1)
    test_path.write_text(tests, encoding="utf-8")

print("Applied cached-profile prewarm deduplication and regression test.")
