from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
test_file = root / "app/src/test/java/com/example/ecgsimulator/EcgSettingsPersistenceTest.kt"
test_file.parent.mkdir(parents=True, exist_ok=True)

content = r'''package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Test

class EcgSettingsPersistenceTest {
    @Test
    fun validPrimarySettingsTakePrecedenceOverBackup() {
        val primary = settingsToJson(EcgSettings(heartRate = 110f, axis = -30f))
        val backup = settingsToJson(EcgSettings(heartRate = 65f, axis = 45f))

        val restored = readSettings(primary, backup)

        assertEquals(110f, restored.heartRate, 0f)
        assertEquals(-30f, restored.axis, 0f)
    }

    @Test
    fun malformedPrimarySettingsRecoverFromValidBackup() {
        val backup = settingsToJson(
            EcgSettings(heartRate = 96f, pr = 210f, qrs = 132f, rhythm = EcgRhythmKeys.MOBITZ_II)
        )

        val restored = readSettings("{truncated-json", backup)

        assertEquals(96f, restored.heartRate, 0f)
        assertEquals(210f, restored.pr, 0f)
        assertEquals(132f, restored.qrs, 0f)
        assertEquals(EcgRhythmKeys.MOBITZ_II, restored.rhythm)
    }

    @Test
    fun missingOrDamagedPrimaryAndBackupFallBackToDefaults() {
        val restored = readSettings("not-json", "also-not-json")

        assertEquals(EcgSettings(), restored)
    }

    @Test
    fun settingsJsonRoundTripPreservesNormalizedValues() {
        val original = EcgSettings(
            heartRate = 118f,
            pr = 196f,
            qrs = 124f,
            qt = 430f,
            gain = 20f,
            speed = 50,
            axis = 120f,
            rhythm = EcgRhythmKeys.COMPLETE_AV_BLOCK,
            pacingMode = "VVI",
            pacingRate = 88f,
            scenarioRhythm = "Брадикардия"
        ).normalized()

        val restored = readSettings(settingsToJson(original))

        assertEquals(original, restored)
    }

    @Test
    fun canonicalScenarioNamesAreTrimmedAndDuplicateKeysResolveDeterministically() {
        val scenarios = linkedMapOf(
            "  Sinus   rhythm " to EcgSettings(heartRate = 70f),
            "Sinus rhythm" to EcgSettings(heartRate = 90f),
            "   " to EcgSettings(heartRate = 120f)
        )

        val canonical = canonicalizeScenarios(scenarios)

        assertEquals(1, canonical.size)
        assertEquals(90f, canonical["Sinus rhythm"]!!.heartRate, 0f)
    }
}
'''
test_file.write_text(content, encoding="utf-8")
print(f"Wrote {test_file}")
