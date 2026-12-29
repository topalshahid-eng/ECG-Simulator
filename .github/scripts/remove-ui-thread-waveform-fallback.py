from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
cache_path = root / "app/src/main/java/com/example/ecgsimulator/EcgWaveformCache.kt"
source = cache_path.read_text(encoding="utf-8")

old = """        if (profile == null) {
            scheduleProfile(beatNo)
            // Correct waveform at this exact point; never wait for the worker.
            return ecgWave(
                safePhase, settings, lead, ventricularTachycardia,
                atrialFibrillation, beatNo
            )
        }
        return interpolate(profile, safePhase)
"""
new = """        if (profile == null) {
            scheduleProfile(beatNo)
            // Never synthesize ECG morphology on the UI/draw caller. Reuse the
            // nearest already-prepared beat for this lead while the requested
            // beat is built on a worker. On a completely cold cache, keep the
            // isoelectric baseline until the first exact profile is published.
            val fallback = findNearestProfile(beatNo)
            return fallback?.let { interpolate(it, safePhase) } ?: 0f
        }
        return interpolate(profile, safePhase)
"""
if source.count(old) != 1:
    raise SystemExit("Expected sample() cold-cache fallback exactly once")
source = source.replace(old, new)

old = """            val profile = currentProfile
            return if (profile == null) {
                ecgWave(safePhase, settings, lead, ventricularTachycardia, atrialFibrillation, beatNo)
            } else {
                interpolate(profile, safePhase)
            }
"""
new = """            val profile = currentProfile
            if (profile != null) return interpolate(profile, safePhase)
            // Keep all expensive waveform synthesis off the Canvas thread.
            // A nearby ready beat is a temporary fallback for the same lead;
            // zero is used only before any profile is ready.
            val fallback = findNearestProfile(beatNo)
            return fallback?.let { interpolate(it, safePhase) } ?: 0f
"""
if source.count(old) != 1:
    raise SystemExit("Expected FrameSampler cold-cache fallback exactly once")
source = source.replace(old, new)

anchor = """    private fun findProfile(beatNo: Int): FloatArray? {
        val snapshot = fastPath
        return if (snapshot?.beatNo == beatNo) snapshot.profile
        else synchronized(profiles) { profiles[beatNo] }?.also {
            fastPath = FastPath(beatNo, it)
        }
    }
"""
addition = anchor + """
    /** Temporary same-lead fallback while the exact beat is built off-thread. */
    private fun findNearestProfile(beatNo: Int): FloatArray? {
        val snapshot = fastPath
        val nearestCached = synchronized(profiles) {
            profiles.entries.minByOrNull { entry ->
                kotlin.math.abs(entry.key.toLong() - beatNo.toLong())
            }?.value
        }
        return nearestCached ?: snapshot?.profile
    }
"""
if source.count(anchor) != 1:
    raise SystemExit("Expected findProfile() anchor exactly once")
source = source.replace(anchor, addition)
source = source.replace(
    "priority = (Thread.NORM_PRIORITY - 1).coerceAtLeast(Thread.MIN_PRIORITY)",
    "priority = Thread.NORM_PRIORITY"
)
source = source.replace("const val PROFILE_WORKER_COUNT = 2", "const val PROFILE_WORKER_COUNT = 3")
cache_path.write_text(source, encoding="utf-8")

test_path = root / "app/src/test/java/com/example/ecgsimulator/EcgWaveformCacheTest.kt"
tests = test_path.read_text(encoding="utf-8")
tests = tests.replace(
    'assertTrue("Test profile unexpectedly used before worker completion", coldValue != 7f)',
    'assertEquals("A cold cache must not synthesize a waveform on the caller thread", 0f, coldValue, 0.00001f)'
)

# Failure and observer tests must respect the asynchronous cold-cache contract.
tests = tests.replace(
    '        val expected = ecgWave(phase, EcgSettings().normalized(), "II", false, false, 21)\\n',
    ''
)
tests = tests.replace(
    'assertEquals(expected, cache.sample(phase, 21), 0.00001f)',
    'assertEquals("Failed profile must not trigger caller-thread synthesis", 0f, cache.sample(phase, 21), 0.00001f)'
)
tests = tests.replace(
    'assertEquals(expected, cache.sample(0.41f, 34), 0.00001f)',
    'assertEquals("Cold cache must not synthesize before worker completion", 0f, cache.sample(0.41f, 34), 0.00001f)'
)
tests = tests.replace(
    'assertEquals(expected, cache.sample(0.41f, 33), 0.00001f)',
    'assertEquals("Cold cache must not synthesize before worker completion", 0f, cache.sample(0.41f, 33), 0.00001f)',
    1
)
tests = tests.replace(
    "fun cacheMissEvaluatesRequestedPointImmediatelyAndWarmsOffThread()",
    "fun cacheMissReturnsWithoutSynthesisAndWarmsOffThread()"
)
tests = tests.replace(
    'assertEquals(expected, cache.sample(phase, 12), 0.00001f)\n\n        assertTrue("Background profile was not prepared"',
    'assertEquals("Cold-cache sample must not run ecgWave on the caller", 0f, cache.sample(phase, 12), 0.00001f)\n\n        assertTrue("Background profile was not prepared"'
)
old_assert = 'assertEquals("A cache miss must return the exact requested waveform point", expected, result.get(5, TimeUnit.SECONDS), 0.00001f)'
if tests.count(old_assert) != 1:
    raise SystemExit("Expected concurrent cache miss assertion exactly once")
tests = tests.replace(
    old_assert,
    'assertEquals("A cold cache must return immediately without UI-thread waveform synthesis", 0f, result.get(5, TimeUnit.SECONDS), 0.00001f)'
)
old_end = """        assertTrue("Background profile did not finish", buildFinished.await(5, TimeUnit.SECONDS))
        assertEquals(1, builderCalls.get())
        assertEquals(1, cache.cachedBeatCount)
"""
new_end = old_end + '        assertEquals("Published worker profile must be used", 28f, cache.sample(phase, 77), 0.00001f)\n'
if tests.count(old_end) != 1:
    raise SystemExit("Expected concurrent cache test completion anchor exactly once")
tests = tests.replace(old_end, new_end)
tests = tests.replace(
    "assertEquals(2, EcgWaveformCache.PROFILE_WORKER_COUNT)",
    "assertEquals(3, EcgWaveformCache.PROFILE_WORKER_COUNT)"
)
test_path.write_text(tests, encoding="utf-8")
print("Removed UI-thread waveform synthesis on cold cache; added nearest-profile fallback and regression coverage.")
