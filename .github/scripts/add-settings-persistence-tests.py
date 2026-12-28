from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
test_file = root / "app/src/test/java/com/example/ecgsimulator/EcgSettingsDataSafetyTest.kt"
test_file.parent.mkdir(parents=True, exist_ok=True)

content = r'''package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class EcgSettingsDataSafetyTest {
    @Test
    fun scenarioIntegerParserAcceptsOnlySafeWholeNumbers() {
        assertEquals(12, safeScenarioInteger(12, -1))
        assertEquals(12, safeScenarioInteger(12.0, -1))
        assertEquals(12, safeScenarioInteger(" 12 ", -1))
        assertEquals(-1, safeScenarioInteger(12.5, -1))
        assertEquals(-1, safeScenarioInteger(Double.NaN, -1))
        assertEquals(-1, safeScenarioInteger("12.0", -1))
        assertEquals(-1, safeScenarioInteger(Long.MAX_VALUE, -1))
        assertEquals(-1, safeScenarioInteger(null, -1))
    }

    @Test
    fun scenarioFloatParserRejectsNonFiniteAndOutOfRangeValues() {
        assertEquals(12.5f, safeScenarioFloat(12.5, -1f), 0f)
        assertEquals(-1f, safeScenarioFloat(Double.NaN, -1f), 0f)
        assertEquals(-1f, safeScenarioFloat(Double.POSITIVE_INFINITY, -1f), 0f)
        assertEquals(-1f, safeScenarioFloat(Double.MAX_VALUE, -1f), 0f)
    }

    @Test
    fun scenarioNamesNormalizeWhitespaceAndInvisibleSeparators() {
        assertEquals("Sinus rhythm", normalizeScenarioName("  Sinus   rhythm "))
        assertEquals("Sinus rhythm", normalizeScenarioName("Sinus\u200Brhythm"))
        assertEquals("", normalizeScenarioName("  \u200B  "))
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

    @Test
    fun canonicalScenarioStoreNeverExceedsFiftyEntries() {
        val scenarios = (1..75).associate { "Scenario $it" to EcgSettings(heartRate = it.toFloat()) }

        val canonical = canonicalizeScenarios(scenarios)

        assertEquals(50, canonical.size)
        assertTrue(canonical.keys.none { it.isBlank() })
    }
}
'''
test_file.write_text(content, encoding="utf-8")
print(f"Wrote {test_file}")
