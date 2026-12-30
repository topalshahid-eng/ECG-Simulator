#!/usr/bin/env python3
# Build trigger after correcting SDK package installation.
from pathlib import Path
import re
import os  # used to locate the extracted project tree

root = Path(os.environ["PROJECT_ROOT"])
canvas = root / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
source = canvas.read_text()

def replace_once(old: str, new: str, label: str) -> None:
    global source
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one target, found {count}")
    source = source.replace(old, new, 1)

replace_once(
    '    val startupRevealSession = remember(leads.toSet()) { EcgStartupRevealSession(leads.toSet()) }\n',
    '',
    "Remove shared 12-lead reveal session"
)
replace_once(
    '                            EcgTrace(Modifier.fillMaxWidth().height(traceHeight), settings, lead, running, style, simulationTimeMs, language, simulationTimeFractionMs, startupRevealSession)',
    '                            EcgTrace(Modifier.fillMaxWidth().height(traceHeight), settings, lead, running, style, simulationTimeMs, language, simulationTimeFractionMs)',
    "Stop passing shared session to each panel"
)
signature = next((line for line in source.splitlines() if line.startswith("internal fun EcgTrace(")), "")
if "sharedStartupRevealSession: EcgStartupRevealSession? = null" not in signature:
    raise SystemExit("EcgTrace does not expose the optional shared session required by TV callers")
replace_once(
    '''    val startupRevealSession = sharedStartupRevealSession ?: remember(lead) {
        EcgStartupRevealSession(setOf(lead))
    }''',
    '''    // Each grid panel gets its own readiness gate unless a specialized caller
    // (for example, TV composition) explicitly supplies a shared session.
    // All panels still share the simulation clock, preserving ECG synchronization.
    val startupRevealSession = sharedStartupRevealSession ?: remember(lead) {
        EcgStartupRevealSession(setOf(lead))
    }''',
    "Give each standard-grid trace its own readiness gate"
)
canvas.write_text(source)

tests = root / "app/src/test/java/com/example/ecgsimulator/EcgStartupRevealSessionTest.kt"
test_source = tests.read_text()
anchor = 'class EcgStartupRevealSessionTest {\n'
test = '''    @Test
    fun eachLeadCanReleaseItsOwnTraceWithoutWaitingForOtherGridPanels() {
        val leadI = EcgStartupRevealSession(setOf("I"))
        val leadV1 = EcgStartupRevealSession(setOf("V1"))
        leadI.begin(7, 10, "waveform", "viewport")
        leadV1.begin(7, 10, "waveform", "viewport")

        leadI.profileReady("I", 7, "waveform")

        assertTrue(leadI.isBeatReady(7))
        assertFalse(leadV1.isBeatReady(7))
        assertFalse(leadI.isComplete())
    }

'''
if test_source.count(anchor) != 1 or "eachLeadCanReleaseItsOwnTraceWithoutWaitingForOtherGridPanels" in test_source:
    raise SystemExit("Could not safely insert independent-lead regression test")
tests.write_text(test_source.replace(anchor, anchor + test, 1))

# Make the existing cold-cache test deterministic: hold the worker until the
# caller-thread baseline assertion has completed, avoiding a scheduler race.
cache_test = root / "app/src/test/java/com/example/ecgsimulator/EcgWaveformCacheTest.kt"
cache_test_source = cache_test.read_text()
old_cache_test = """        val built = CountDownLatch(1)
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
        assertEquals("A cold cache must not synthesize a waveform on the caller thread", 0f, coldValue, 0.00001f)
        assertTrue("Background profile did not finish", built.await(5, TimeUnit.SECONDS))
"""
new_cache_test = """        val built = CountDownLatch(1)
        val workerStarted = CountDownLatch(1)
        val releaseWorker = CountDownLatch(1)
        val settings = EcgSettings().normalized()
        val cache = EcgWaveformCache(
            settings = settings,
            lead = "II",
            ventricularTachycardia = false,
            atrialFibrillation = false,
            onProfileBuilt = { if (it == 9) built.countDown() },
            profileBuilderForTest = {
                workerStarted.countDown()
                releaseWorker.await(5, TimeUnit.SECONDS)
                FloatArray(EcgWaveformCache.DEFAULT_SAMPLE_COUNT) { 7f }
            }
        )
        val sampler = cache.newFrameSampler()
        val phase = 0.417f

        val coldValue = sampler.sample(phase, 9)
        assertTrue("Background profile worker did not start", workerStarted.await(5, TimeUnit.SECONDS))
        assertEquals("A cold cache must not synthesize a waveform on the caller thread", 0f, coldValue, 0.00001f)
        releaseWorker.countDown()
        assertTrue("Background profile did not finish", built.await(5, TimeUnit.SECONDS))
"""
if cache_test_source.count(old_cache_test) != 1:
    raise SystemExit("Exact cold-cache test block was not found exactly once; refusing unsafe patch")

cache_test.write_text(cache_test_source.replace(old_cache_test,new_cache_test,1))

gradle = root / "app/build.gradle.kts"
g = gradle.read_text()
m_code = re.search(r'(?m)^\s*versionCode\s*=\s*(\d+)\s*$', g)
m_name = re.search(r'(?m)^\s*versionName\s*=\s*"([^"]+)"\s*$', g)
if not m_code or not m_name or (int(m_code.group(1)), m_name.group(1)) != (280, "1.1.170"):
    raise SystemExit("Expected exact base version 1.1.170 / versionCode 280")
g = g[:m_code.start(1)] + "281" + g[m_code.end(1):]
m_name = re.search(r'(?m)^\s*versionName\s*=\s*"([^"]+)"\s*$', g)
g = g[:m_name.start(1)] + "1.1.171" + g[m_name.end(1):]
gradle.write_text(g)
(root / "RELEASE_NOTES_1.1.171.md").write_text("""# ECG Simulator 1.1.171

- Fixed standard 12-lead startup gating: each lead prepares and reveals independently.
- A delayed waveform profile in one panel can no longer hold all other panels at an isoelectric baseline.
- All 12 traces continue to use the same simulation clock, preserving beat timing and synchronization.
- The single-lead reveal path and waveform rendering algorithm are otherwise unchanged.
""")
print("Applied independent per-lead reveal gating and bumped version to 1.1.171.")
