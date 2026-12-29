from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
models = root / "app/src/main/java/com/example/ecgsimulator/EcgModels.kt"
tests = root / "app/src/test/java/com/example/ecgsimulator/EcgScenarioOptionIdTest.kt"

src = models.read_text()
needle = """internal fun EcgSettings.selectedScenarioOptionId(
    group: EcgScenarioGroupId
): EcgScenarioOptionId? = selectedScenarioOptionIds().getOrNull(group.legacyIndex)
"""
addition = needle + """
// Named typed view for consumers that need the complete selection snapshot.
// Missing or unknown legacy labels are omitted instead of being guessed.
internal fun EcgSettings.selectedScenarioOptionIdsByGroup(): Map<EcgScenarioGroupId, EcgScenarioOptionId> =
    EcgScenarioGroupId.values().mapNotNull { group ->
        selectedScenarioOptionId(group)?.let { group to it }
    }.toMap()
"""
if "selectedScenarioOptionIdsByGroup()" not in src:
    if needle not in src:
        raise SystemExit("Typed single-group accessor not found")
    models.write_text(src.replace(needle, addition, 1))

test_src = tests.read_text()
test_add = """
    @Test
    fun typedGroupMapContainsEveryKnownSelectionWithItsOwnGroup() {
        val settings = EcgSettings(
            scenarioRhythm = "Синусовый ритм",
            scenarioConduction = "AV-блокада I",
            scenarioAxis = "Отклонение ЭОС влево",
            scenarioMorphology = "ИМпST передний",
            scenarioElectrolyte = "Гипокалиемия",
            scenarioPacing = "Предсердная стимуляция (AAI)"
        )
        val mapped = settings.selectedScenarioOptionIdsByGroup()
        assertEquals(EcgScenarioGroupId.values().toSet(), mapped.keys)
        mapped.forEach { (group, option) -> assertEquals(group, option.group) }
        assertEquals(settings.selectedScenarioOptionIds().filterNotNull().toSet(), mapped.values.toSet())
    }

    @Test
    fun typedGroupMapOmitsUnknownLegacyLabelsWithoutShiftingOtherGroups() {
        val settings = EcgSettings(
            scenarioRhythm = "unknown rhythm",
            scenarioConduction = "AV-блокада I",
            scenarioAxis = "unknown axis",
            scenarioMorphology = "ГЛЖ"
        )
        val mapped = settings.selectedScenarioOptionIdsByGroup()
        assertEquals(false, mapped.containsKey(EcgScenarioGroupId.RHYTHM))
        assertEquals(false, mapped.containsKey(EcgScenarioGroupId.AXIS))
        assertEquals("AV-блокада I", mapped[EcgScenarioGroupId.CONDUCTION]?.legacyLabel)
        assertEquals("ГЛЖ", mapped[EcgScenarioGroupId.MORPHOLOGY]?.legacyLabel)
    }

"""
if "typedGroupMapContainsEveryKnownSelectionWithItsOwnGroup" not in test_src:
    pos = test_src.rfind("}")
    if pos < 0:
        raise SystemExit("Test class closing brace not found")
    tests.write_text(test_src[:pos] + test_add + test_src[pos:])
print("Added typed scenario selection map and regression tests")
