from pathlib import Path

root = Path("source-project")

def replace(rel, old, new):
    path = root / rel
    source = path.read_text(encoding="utf-8")
    if old not in source:
        raise SystemExit(f"Patch anchor not found in {rel}: {old[:120]!r}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")

replace("app/src/main/java/com/example/ecgsimulator/EcgRhythmTiming.kt",
'''    val cycle = va + av
    if (cycle <= 0f) return null
    return PmtReentryTiming(
        vaConductionMs = va,
        avDelayMs = av,
        cycleLengthMs = cycle,
        rateBpm = 60_000f / cycle,
        retrogradeAtrialPhase = (ventricularQrsPhase + va / cycle) % 1f,
        ventricularQrsPhase = ventricularQrsPhase.coerceIn(0f, 1f),
        retrogradePBlockedByPvarp = va < pvarp
    )''',
'''    val cycle = va + av
    if (cycle <= 0f) return null
    val qrsPhase = ventricularQrsPhase.coerceIn(0f, 1f)
    return PmtReentryTiming(
        vaConductionMs = va,
        avDelayMs = av,
        cycleLengthMs = cycle,
        rateBpm = 60_000f / cycle,
        retrogradeAtrialPhase = (qrsPhase + va / cycle) % 1f,
        ventricularQrsPhase = qrsPhase,
        // An atrial event at the PVARP boundary is still refractory.
        retrogradePBlockedByPvarp = va <= pvarp
    )''')

replace("app/src/main/java/com/example/ecgsimulator/EcgRhythmTiming.kt",
'''        ventricularOutputAmplitude >= 1.0f && atrialSensitivity <= 3.0f''',
'''        ventricularOutputAmplitude >= 1.0f && atrialSensitivity <= 1.5f''')

replace("app/src/test/java/com/example/ecgsimulator/PacingModesWaveformTest.kt",
'''        assertTrue("PVARP longer than VA conduction should block the retrograde P", blocked.retrogradePBlockedByPvarp)
        assertTrue("Invalid timing must be rejected", pmtReentryTiming(Float.NaN, 250f) == null)''',
'''        assertTrue("PVARP longer than VA conduction should block the retrograde P", blocked.retrogradePBlockedByPvarp)
        val boundary = pmtReentryTiming(avDelayMs = 150f, pvarpMs = 300f)!!
        assertTrue("A retrograde P exactly at the PVARP boundary is refractory", boundary.retrogradePBlockedByPvarp)
        val outsideBoundary = pmtReentryTiming(avDelayMs = 150f, pvarpMs = 299.9f)!!
        assertTrue("A retrograde P just beyond PVARP is trackable", !outsideBoundary.retrogradePBlockedByPvarp)
        val clampedPhase = pmtReentryTiming(150f, 250f, 300f, 1.2f)!!
        assertEquals(1f, clampedPhase.ventricularQrsPhase, 0.0001f)
        assertEquals(0.6666667f, clampedPhase.retrogradeAtrialPhase, 0.001f)
        assertTrue("Invalid timing must be rejected", pmtReentryTiming(Float.NaN, 250f) == null)''')

replace("app/src/test/java/com/example/ecgsimulator/PacingModesWaveformTest.kt",
'''            atrialSensitivity = 3f,
            ventricularOutputAmplitude = 3.5f''',
'''            atrialSensitivity = 1.5f,
            ventricularOutputAmplitude = 3.5f''')

replace("app/src/test/java/com/example/ecgsimulator/PacingModesWaveformTest.kt",
'''        val nonDdd = active.copy(pacingMode = "VVI").normalized()
        assertTrue("PMT tracking requires DDD mode", !nonDdd.isPmtReentryActive())''',
'''        val undersensitive = active.copy(atrialSensitivity = 3f).normalized()
        assertTrue("A retrograde P below the programmed sensitivity threshold must not be tracked",
            !undersensitive.isPmtReentryActive())
        val nonDdd = active.copy(pacingMode = "VVI").normalized()
        assertTrue("PMT tracking requires DDD mode", !nonDdd.isPmtReentryActive())''')

gradle = root / "app/build.gradle.kts"
g = gradle.read_text(encoding="utf-8")
if 'versionCode = 337' not in g or 'versionName = "1.1.227"' not in g:
    raise SystemExit("Unexpected baseline version")
gradle.write_text(g.replace('versionCode = 337', 'versionCode = 338', 1).replace('versionName = "1.1.227"', 'versionName = "1.1.228"', 1), encoding="utf-8")
(root / "RELEASE_NOTES_1.1.228.md").write_text("""# ECG Simulator 1.1.228 — PMT timing and sensing refinement

- Treats the exact VA/PVARP boundary as refractory, preventing false PMT tracking.
- Requires atrial sensitivity sufficient to sense the modeled retrograde P wave.
- Adds regression coverage for the PVARP boundary, just-outside timing, phase clamping, and atrial undersensing.
- Existing scenarios and the DDD-only PMT constraint are retained.
""", encoding="utf-8")
print("PMT timing and sensing refinement applied.")
