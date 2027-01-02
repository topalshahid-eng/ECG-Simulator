from pathlib import Path

ROOT = Path("source-project")
BASE = ROOT / "app/src/main/java/com/example/ecgsimulator"
TESTS = ROOT / "app/src/test/java/com/example/ecgsimulator"
BUILD = ROOT / "app/build.gradle.kts"

def replace_once(path: Path, old: str, new: str, label: str) -> None:
    source = path.read_text()
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one exact match, found {count}")
    path.write_text(source.replace(old, new, 1))

def replace_all(path: Path, old: str, new: str, expected: int | None = None) -> None:
    source = path.read_text()
    count = source.count(old)
    if count == 0 or (expected is not None and count != expected):
        raise SystemExit(f"{path.name}: expected {expected or 'at least one'} matches for {old!r}, found {count}")
    path.write_text(source.replace(old, new))

typed = BASE / "EcgScenarioTypedState.kt"
source = typed.read_text()
source = source.replace(
    "// Rhythm selection is now a typed identity; the remaining five dimensions\n"
    "// are migrated independently to avoid a risky all-at-once state rewrite.",
    "// All six scenario dimensions are stored as typed identities. Legacy labels\n"
    "// are projected only at persistence and presentation boundaries."
)
source = source.replace(
    "// Resolve a group from its named persisted field instead of relying on the\n"
    "// historical six-slot list order. The legacy list remains available to adapters.",
    "// Resolve each group from its typed field. The legacy label list is only a\n"
    "// presentation/persistence projection, never the source of selection state."
)

list_start = source.index("internal fun EcgSettings.selectedScenarioOptionIds():")
list_end = source.index("internal fun EcgSettings.selectedScenarioOptionId(", list_start)
source = source[:list_start] + source[list_end:]

legacy_start = source.index("private fun EcgSettings.legacyScenarioValue(")
legacy_end = source.index("internal fun EcgSettings.selectedScenarioOptionId(", legacy_start)
source = source[:legacy_start] + source[legacy_end:]

accessor_start = source.index("internal fun EcgSettings.selectedScenarioOptionId(")
accessor_end = source.index("// Named typed view", accessor_start)
source = source[:accessor_start] + """internal fun EcgSettings.selectedScenarioOptionId(
    group: EcgScenarioGroupId
): EcgScenarioOptionId? {
    val typed = when (group) {
        EcgScenarioGroupId.RHYTHM -> scenarioRhythm
        EcgScenarioGroupId.CONDUCTION -> scenarioConduction
        EcgScenarioGroupId.AXIS -> scenarioAxis
        EcgScenarioGroupId.MORPHOLOGY -> scenarioMorphology
        EcgScenarioGroupId.ELECTROLYTE -> scenarioElectrolyte
        EcgScenarioGroupId.PACING -> scenarioPacing
    }
    return typed ?: EcgScenarioOptionId.fromLegacy(group, scenarioSelections(this).getOrNull(group.legacyIndex))
}

""" + source[accessor_end:]
typed.write_text(source)

test = TESTS / "EcgScenarioOptionIdTest.kt"
replace_once(
    test,
    """        val ids = EcgSettings().selectedScenarioOptionIds()
        assertEquals(6, ids.size)
        assertTrue(ids.all { it != null })
        assertEquals(EcgScenarioGroupId.RHYTHM, ids[0]?.group)
        assertEquals(EcgScenarioGroupId.CONDUCTION, ids[1]?.group)
        assertEquals(EcgScenarioGroupId.AXIS, ids[2]?.group)
        assertEquals(EcgScenarioGroupId.MORPHOLOGY, ids[3]?.group)
        assertEquals(EcgScenarioGroupId.ELECTROLYTE, ids[4]?.group)
        assertEquals(EcgScenarioGroupId.PACING, ids[5]?.group)""",
    """        val mapped = EcgSettings().selectedScenarioOptionIdsByGroup()
        assertEquals(6, mapped.size)
        assertEquals(EcgScenarioGroupId.values().toSet(), mapped.keys)
        mapped.forEach { (group, option) -> assertEquals(group, option.group) }""",
    "replace duplicate typed list snapshot test",
)
replace_once(
    test,
    "        val all = settings.selectedScenarioOptionIds()\n"
    "        EcgScenarioGroupId.values().forEach { group ->\n"
    "            assertEquals(all[group.legacyIndex], settings.selectedScenarioOptionId(group))\n"
    "        }",
    "        val all = settings.selectedScenarioOptionIdsByGroup()\n"
    "        EcgScenarioGroupId.values().forEach { group ->\n"
    "            assertEquals(all[group], settings.selectedScenarioOptionId(group))\n"
    "        }",
    "single group accessor consistency",
)
replace_once(
    test,
    "    fun singleGroupAccessorReturnsNullForUnknownAndEmptyLegacyValues() {",
    "    fun missingTypedSelectionsResolveToCurrentDefaultsAndUnknownLabelsRemainUnmapped() {",
    "rename missing typed selection test",
)
replace_once(
    test,
    "            settings.selectedScenarioOptionIds()[EcgScenarioGroupId.MORPHOLOGY.legacyIndex],",
    "            settings.selectedScenarioOptionIdsByGroup()[EcgScenarioGroupId.MORPHOLOGY],",
    "remove typed list usage in wrong group test",
)
replace_once(
    test,
    "        assertEquals(settings.selectedScenarioOptionIds().filterNotNull().toSet(), mapped.values.toSet())\n",
    "",
    "remove duplicate list-map equality assertion",
)

# Add a model invariant test: a typed ID from one group cannot inhabit another field.
anchor = """    @Test
    fun typedGroupMapOmitsUnknownLegacyLabelsWithoutShiftingOtherGroups() {"""
insert = """    @Test
    fun normalizationRejectsTypedIdsStoredUnderTheWrongGroup() {
        val invalid = EcgSettings(
            scenarioRhythm = EcgScenarioOptionId(EcgScenarioGroupId.PACING, "Желудочковая стимуляция (VVI)"),
            scenarioConduction = EcgScenarioOptionId(EcgScenarioGroupId.AXIS, "Отклонение ЭОС влево"),
            scenarioPacing = EcgScenarioOptionId(EcgScenarioGroupId.RHYTHM, "Синусовый ритм")
        ).normalized()
        assertNull(invalid.scenarioRhythm)
        assertNull(invalid.scenarioConduction)
        assertNull(invalid.scenarioPacing)
    }

""" + anchor
replace_once(test, anchor, insert, "add typed group normalization test")

# Ensure the old list snapshot API has no remaining production or test callers.
for path in list(BASE.glob("*.kt")) + list(TESTS.glob("*.kt")):
    if "selectedScenarioOptionIds()" in path.read_text():
        raise SystemExit(f"Obsolete list snapshot API remains in {path.name}")

build = BUILD.read_text()
if 'versionCode = 374' not in build or 'versionName = "1.1.264"' not in build:
    raise SystemExit("Expected source version 1.1.264/374")
BUILD.write_text(build.replace("versionCode = 374", "versionCode = 375", 1).replace(
    'versionName = "1.1.264"', 'versionName = "1.1.265"', 1
))

print("Removed duplicate typed list API and dead string fallback path; all six fields now resolve directly by typed group; version 1.1.265/375.")
