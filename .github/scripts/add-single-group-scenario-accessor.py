from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
models = root / "app/src/main/java/com/example/ecgsimulator/EcgModels.kt"
tests = root / "app/src/test/java/com/example/ecgsimulator/EcgScenarioOptionIdTest.kt"
src = models.read_text()
needle = """internal fun EcgSettings.selectedScenarioOptionIds(): List<EcgScenarioOptionId?> {
    val selected = scenarioSelections(this)
    return EcgScenarioGroupId.values().map { group ->
        EcgScenarioOptionId.fromLegacy(group, selected.getOrNull(group.legacyIndex))
    }
}
"""
addition = needle + """
// Typed single-dimension accessor for domain/UI consumers. Unknown legacy labels
// remain null; callers never need to index the six-element list themselves.
internal fun EcgSettings.selectedScenarioOptionId(
    group: EcgScenarioGroupId
): EcgScenarioOptionId? = selectedScenarioOptionIds().getOrNull(group.legacyIndex)
"""
if "internal fun EcgSettings.selectedScenarioOptionId(" not in src:
    if needle not in src:
        raise SystemExit("Expected selectedScenarioOptionIds block not found")
    models.write_text(src.replace(needle, addition, 1))

test_src = tests.read_text()
test_add = """
    @Test
    fun singleGroupAccessorMatchesTypedListForEveryGroup() {
        val settings = EcgSettings(
            scenarioRhythm = "Синусовый ритм",
            scenarioConduction = "AV-блокада I",
            scenarioAxis = "Отклонение ЭОС влево",
            scenarioMorphology = "БЛНПГ",
            scenarioElectrolyte = "Гипокалиемия",
            scenarioPacing = "AAI"
        )
        val all = settings.selectedScenarioOptionIds()
        EcgScenarioGroupId.values().forEach { group ->
            assertEquals(all[group.legacyIndex], settings.selectedScenarioOptionId(group))
        }
    }

    @Test
    fun singleGroupAccessorReturnsNullForUnknownAndEmptyLegacyValues() {
        val settings = EcgSettings(
            scenarioRhythm = "unknown legacy rhythm",
            scenarioConduction = "unknown legacy conduction"
        )
        assertNull(settings.selectedScenarioOptionId(EcgScenarioGroupId.RHYTHM))
        assertNull(settings.selectedScenarioOptionId(EcgScenarioGroupId.CONDUCTION))
    }

"""
if "singleGroupAccessorMatchesTypedListForEveryGroup" not in test_src:
    marker = "}"
    pos = test_src.rfind(marker)
    if pos < 0:
        raise SystemExit("Test class closing brace not found")
    test_src = test_src[:pos] + test_add + test_src[pos:]
    tests.write_text(test_src)
print("Added typed single-group scenario accessor and regression tests")
