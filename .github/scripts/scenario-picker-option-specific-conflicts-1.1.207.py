from pathlib import Path
import os, re

root = Path(os.environ["PROJECT_ROOT"])
base = root / "app/src/main/java/com/example/ecgsimulator"

rules = base / "EcgScenarioRules.kt"
r = rules.read_text(encoding="utf-8")
anchor = """internal fun scenarioIsDominant(value: String): Boolean = value.endsWith("*")
"""
addition = anchor + """
// Enable/disable each candidate independently. A conflict with the currently
// selected option must not grey out every option in the same group.
internal fun scenarioOptionIsEnabled(
    option: EcgScenarioOptionId?,
    selected: Map<EcgScenarioGroupId, EcgScenarioOptionId>
): Boolean {
    if (!scenarioOptionHasWaveformSupport(option)) return false
    val conflicts = selected.values.any { other ->
        other.group != option?.group && scenarioConflict(option, other)
    }
    return !conflicts || scenarioIsDominant(option)
}
"""
if r.count(anchor) != 1:
    raise SystemExit(f"Expected one rules insertion anchor, found {r.count(anchor)}")
rules.write_text(r.replace(anchor, addition), encoding="utf-8")

picker = base / "ScenarioPicker.kt"
p = picker.read_text(encoding="utf-8")
old = "val disabled = !implemented || overridingGroup != null || (conflict && !scenarioIsDominant(option))"
new = "val disabled = !scenarioOptionIsEnabled(option, selected)"
if p.count(old) != 1:
    raise SystemExit(f"Expected one picker disable expression, found {p.count(old)}")
p = p.replace(old, new)
picker.write_text(p, encoding="utf-8")

gradle = root / "app/build.gradle.kts"
g = gradle.read_text(encoding="utf-8")
g, n1 = re.subn(r'versionCode\\s*=\\s*316', 'versionCode = 317', g, count=1)
g, n2 = re.subn(r'versionName\\s*=\\s*"1\\.1\\.206"', 'versionName = "1.1.207"', g, count=1)
if n1 != 1 or n2 != 1:
    raise SystemExit("Could not safely bump version to 1.1.207 / 317")
gradle.write_text(g, encoding="utf-8")

test = root / "app/src/test/java/com/example/ecgsimulator/ScenarioPickerOptionSpecificEnablementTest.kt"
if test.exists():
    raise SystemExit("Regression test already exists")
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ScenarioPickerOptionSpecificEnablementTest {
    @Test
    fun unrelatedCandidateIsNotGreyedOutByConflictOfCurrentSelection() {
        val rhythm = EcgScenarioOptionId.fromLegacy(
            EcgScenarioGroupId.RHYTHM, "Фибрилляция предсердий"
        )!!
        val currentConduction = EcgScenarioOptionId.fromLegacy(
            EcgScenarioGroupId.CONDUCTION, "AV-блокада II — Mobitz I"
        )!!
        val candidate = EcgScenarioOptionId.fromLegacy(
            EcgScenarioGroupId.CONDUCTION, "Блокада ножки + AV-блокада III"
        )!!

        val selected = mapOf(
            EcgScenarioGroupId.RHYTHM to rhythm,
            EcgScenarioGroupId.CONDUCTION to currentConduction
        )

        assertTrue(scenarioConflict(rhythm, currentConduction))
        assertFalse(scenarioConflict(rhythm, candidate))
        assertTrue(scenarioOptionIsEnabled(candidate, selected))
    }

    @Test
    fun unsupportedCandidateRemainsDisabled() {
        val unsupported = EcgScenarioOptionId.fromLegacy(
            EcgScenarioGroupId.CONDUCTION, "AV-диссоциация с захватом (capture beats)"
        )!!
        assertFalse(scenarioOptionIsEnabled(unsupported, emptyMap()))
    }
}
""", encoding="utf-8")
print("Applied candidate-specific picker gating and regression tests")
