from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
rules = root / "app/src/main/java/com/example/ecgsimulator/EcgScenarioRules.kt"
test = root / "app/src/test/java/com/example/ecgsimulator/EcgScenarioTypedConflictTest.kt"

source = rules.read_text(encoding="utf-8")
old = "internal fun scenarioConflict(a: String, groupA: Int, b: String, groupB: Int): Boolean {"
if old in source:
    source = source.replace(old, "private fun scenarioConflictLegacy(a: String, groupA: Int, b: String, groupB: Int): Boolean {", 1)
    source += """

// Typed domain entry point. Null/unknown options fail closed rather than
// silently matching a different scenario.
internal fun scenarioConflict(a: EcgScenarioOptionId?, b: EcgScenarioOptionId?): Boolean {
    if (a == null || b == null) return false
    return scenarioConflictLegacy(a.legacyLabel, a.group.legacyIndex, b.legacyLabel, b.group.legacyIndex)
}

// Compatibility adapter for existing callers and persisted legacy labels.
// Catalogued values are resolved to typed identities before conflict rules run.
internal fun scenarioConflict(a: String, groupA: Int, b: String, groupB: Int): Boolean {
    val typedGroupA = EcgScenarioGroupId.fromLegacyIndex(groupA) ?: return false
    val typedGroupB = EcgScenarioGroupId.fromLegacyIndex(groupB) ?: return false
    val typedA = EcgScenarioOptionId.fromLegacy(typedGroupA, a)
    val typedB = EcgScenarioOptionId.fromLegacy(typedGroupB, b)
    if (typedA == null || typedB == null) {
        return scenarioConflictLegacy(a, groupA, b, groupB)
    }
    return scenarioConflict(typedA, typedB)
}
"""
    rules.write_text(source, encoding="utf-8")
elif "internal fun scenarioConflict(a: EcgScenarioOptionId?, b: EcgScenarioOptionId?)" not in source:
    raise SystemExit("Could not locate legacy scenario conflict function.")

if test.exists():
    raise SystemExit("EcgScenarioTypedConflictTest.kt already exists; refusing to overwrite.")

test.parent.mkdir(parents=True, exist_ok=True)
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class EcgScenarioTypedConflictTest {
    @Test
    fun typedAndLegacyEntrypointsMatchAcrossTheEntireScenarioCatalog() {
        EcgScenarioGroupId.values().forEach { groupA ->
            EcgScenarioGroupId.values().filter { it != groupA }.forEach { groupB ->
                scenarioGroups[groupA.legacyIndex].options.forEach { optionA ->
                    scenarioGroups[groupB.legacyIndex].options.forEach { optionB ->
                        val typedA = EcgScenarioOptionId.fromLegacy(groupA, optionA)
                        val typedB = EcgScenarioOptionId.fromLegacy(groupB, optionB)
                        assertEquals(
                            "Mismatch for " + optionA + " (" + groupA.name + ") and " + optionB + " (" + groupB.name + ")",
                            scenarioConflict(optionA, groupA.legacyIndex, optionB, groupB.legacyIndex),
                            scenarioConflict(typedA, typedB)
                        )
                    }
                }
            }
        }
    }

    @Test
    fun typedConflictEntryPointFailsClosedForUnknownOptions() {
        assertFalse(scenarioConflict(null, EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, "ЖТ")))
        assertFalse(scenarioConflict(EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, "ЖТ"), null))
        assertFalse(scenarioConflict(null, null))
    }

    @Test
    fun typedConflictRulesRetainDominantScenarioBehavior() {
        val asystole = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, "Асистолия*")
        val axis = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.AXIS, "Отклонение ЭОС влево")
        val avBlock = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, "AV-блокада III")
        assertTrue(scenarioConflict(asystole, avBlock))
        assertFalse(scenarioConflict(asystole, axis))
    }
}
""", encoding="utf-8")
print("Added typed scenario conflict entry points and exhaustive catalog parity tests.")
