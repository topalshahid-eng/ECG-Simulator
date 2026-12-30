#!/usr/bin/env python3
from pathlib import Path
import os
import re

root = Path(os.environ["PROJECT_ROOT"])
session = root / "app/src/main/java/com/example/ecgsimulator/EcgStartupRevealSession.kt"
source = session.read_text()
old = """        if (cacheGeneration != cacheGenerationKey || viewportGeneration != viewportGenerationKey) {
            cacheGeneration = cacheGenerationKey
            viewportGeneration = viewportGenerationKey
            this.firstRequiredBeat = safeFirst
            this.lastRequiredBeat = safeLast
            readyByBeat.clear()
            completedLeads.clear()
            readyThrough = safeFirst - 1
        }"""
new = """        val waveformChanged = cacheGeneration != cacheGenerationKey
        val viewportChanged = viewportGeneration != viewportGenerationKey
        if (waveformChanged || viewportChanged) {
            cacheGeneration = cacheGenerationKey
            viewportGeneration = viewportGenerationKey
            this.firstRequiredBeat = safeFirst
            this.lastRequiredBeat = safeLast
            readyByBeat.clear()
            completedLeads.clear()
            readyThrough = safeFirst - 1
        }
        // A new ECG scenario creates a new waveform generation. Restart only
        // the progressive reveal for that new morphology; otherwise a session
        // completed by the previous scenario can leave the new trace fully
        // revealed (or keep an old, nearly-finished reveal front).
        if (waveformChanged) {
            complete = false
            revealFrontPositionPx = null
            lastRevealSimulationTimeMs = null
            lastRevealWidthPx = null
        }"""
if source.count(old) != 1:
    raise SystemExit("Could not locate EcgStartupRevealSession.begin block exactly once")
session.write_text(source.replace(old, new, 1))

tests = root / "app/src/test/java/com/example/ecgsimulator/EcgStartupRevealSessionTest.kt"
t = tests.read_text()
old_test = """    @Test
    fun settingsGenerationResetsReadinessWithoutRestartingReveal() {
        val session = EcgStartupRevealSession(setOf("I"))
        session.begin(8, 12, "waveform-old", "viewport-old")
        listOf(8, 9, 10, 11, 12).forEach { session.profileReady("I", it, "waveform-old") }
        assertEquals(500f, session.revealFrontPx(500f, 200f, 1_000.0, true), 0.001f)
        assertEquals(400f, session.revealFrontPx(500f, 200f, 1_500.0, true), 0.001f)
        session.begin(10, 14, "waveform-new", "viewport-new")
        assertFalse(session.isBeatReady(10))
        assertEquals(400f, session.revealFrontPx(500f, 200f, 1_500.0, false), 0.001f)
        assertEquals(350f, session.revealFrontPx(500f, 200f, 1_750.0, false), 0.001f)
        // In-flight callbacks from the old waveform cache cannot release new beats.
        session.profileReady("I", 10, "waveform-old")
        assertFalse(session.isBeatReady(10))
        session.profileReady("I", 10, "waveform-new")
        assertTrue(session.isBeatReady(10))
    }"""
new_test = """    @Test
    fun newScenarioGenerationRestartsRevealFromRightAfterItsProfilesAreReady() {
        val session = EcgStartupRevealSession(setOf("I"))
        session.begin(8, 12, "waveform-old", "viewport-old")
        listOf(8, 9, 10, 11, 12).forEach { session.profileReady("I", it, "waveform-old") }
        assertEquals(500f, session.revealFrontPx(500f, 200f, 1_000.0, true), 0.001f)
        assertEquals(0f, session.revealFrontPx(500f, 200f, 3_500.0, true), 0.001f)
        session.markLeadViewportReady("I")
        assertTrue(session.isComplete())

        session.begin(10, 14, "waveform-new", "viewport-new")
        assertFalse(session.isComplete())
        assertFalse(session.isBeatReady(10))
        // The new scenario starts at the right edge, not at the old scenario's
        // completed left edge. Profile preparation time does not consume reveal.
        assertEquals(500f, session.revealFrontPx(500f, 200f, 4_000.0, false), 0.001f)
        assertEquals(500f, session.revealFrontPx(500f, 200f, 4_500.0, false), 0.001f)
        // In-flight callbacks from the old waveform cache cannot release new beats.
        session.profileReady("I", 10, "waveform-old")
        assertFalse(session.isBeatReady(10))
        session.profileReady("I", 10, "waveform-new")
        assertTrue(session.isBeatReady(10))
        assertEquals(500f, session.revealFrontPx(500f, 200f, 4_500.0, true), 0.001f)
        assertEquals(400f, session.revealFrontPx(500f, 200f, 5_000.0, true), 0.001f)
    }"""
if t.count(old_test) != 1:
    raise SystemExit("Could not locate existing generation regression test exactly once")
tests.write_text(t.replace(old_test, new_test, 1))

gradle = root / "app/build.gradle.kts"
g = gradle.read_text()
mc = re.search(r'(?m)^\s*versionCode\s*=\s*(\d+)\s*$', g)
mn = re.search(r'(?m)^\s*versionName\s*=\s*"([^"]+)"\s*$', g)
if not mc or not mn or (int(mc.group(1)), mn.group(1)) != (281, "1.1.171"):
    raise SystemExit("Expected exact base version 1.1.171 / versionCode 281")
g = g[:mc.start(1)] + "282" + g[mc.end(1):]
mn = re.search(r'(?m)^\s*versionName\s*=\s*"([^"]+)"\s*$', g)
g = g[:mn.start(1)] + "1.1.172" + g[mn.end(1):]
gradle.write_text(g)
(root / "RELEASE_NOTES_1.1.172.md").write_text("""# ECG Simulator 1.1.172

- Fixed progressive ECG trace appearance after switching between scenario buttons.
- A new waveform/scenario generation now resets its reveal front and completion state.
- The new scenario waits for its own waveform profiles, then reveals smoothly from right to left.
- Existing waveform synthesis, individual-lead rendering and shared simulation clock are unchanged.
""")
print("Applied scenario-generation reveal reset; version 1.1.172.")
