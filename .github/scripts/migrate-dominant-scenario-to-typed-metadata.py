from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
models = root / "app/src/main/java/com/example/ecgsimulator/EcgModels.kt"
rules = root / "app/src/main/java/com/example/ecgsimulator/EcgScenarioRules.kt"
picker = root / "app/src/main/java/com/example/ecgsimulator/ScenarioPicker.kt"
tests = root / "app/src/test/java/com/example/ecgsimulator/EcgScenarioOptionIdTest.kt"

s = models.read_text(encoding="utf-8")
old = """internal data class EcgScenarioOptionId(
    val group: EcgScenarioGroupId,
    val legacyLabel: String
) {
    companion object {
        fun fromLegacy(group: EcgScenarioGroupId, value: String?): EcgScenarioOptionId? {
            val normalized = value?.removeSuffix("*")?.trim()?.takeIf { it.isNotEmpty() } ?: return null
            val options = scenarioGroups.getOrNull(group.legacyIndex)?.options ?: return null
            return options.firstOrNull { it.removeSuffix("*") == normalized }
                ?.let { EcgScenarioOptionId(group, it.removeSuffix("*")) }
        }
    }
}
"""
new = """internal data class EcgScenarioOptionId(
    val group: EcgScenarioGroupId,
    val legacyLabel: String,
    // Selection metadata, not part of the visible/persisted label.
    val isDominant: Boolean = false
) {
    companion object {
        fun fromLegacy(group: EcgScenarioGroupId, value: String?): EcgScenarioOptionId? {
            val raw = value?.trim()?.takeIf { it.isNotEmpty() } ?: return null
            val dominant = raw.endsWith("*")
            val normalized = raw.removeSuffix("*").trim()
            val options = scenarioGroups.getOrNull(group.legacyIndex)?.options ?: return null
            return options.firstOrNull { it.removeSuffix("*") == normalized }
                ?.let { EcgScenarioOptionId(group, it.removeSuffix("*"), dominant || it.endsWith("*")) }
        }
    }
}
"""
if new not in s:
    if old not in s:
        raise SystemExit("EcgScenarioOptionId declaration did not match; refusing partial migration")
    models.write_text(s.replace(old, new, 1), encoding="utf-8")

s = rules.read_text(encoding="utf-8")
old = "internal fun scenarioIsDominant(value: String): Boolean = value.endsWith(\"*\")"
new = """internal fun scenarioIsDominant(option: EcgScenarioOptionId?): Boolean =
    option?.isDominant == true

// Compatibility adapter for legacy labels at persistence/UI boundaries.
internal fun scenarioIsDominant(value: String): Boolean = value.endsWith("*")"""
if new not in s:
    if old not in s:
        raise SystemExit("Dominant scenario helper did not match")
    rules.write_text(s.replace(old, new, 1), encoding="utf-8")

s = picker.read_text(encoding="utf-8")
replacements = [
    ("val dominant = selected.indexOfFirst { scenarioIsDominant(it) }",
     "val dominant = selectedIds.indexOfFirst { scenarioIsDominant(it) }"),
    ("val disabled = overridden || (conflict && !scenarioIsDominant(option))",
     "val optionId = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.values()[index], option)\n                                    val disabled = overridden || (conflict && !scenarioIsDominant(optionId))"),
    ("if (scenarioIsDominant(option)) \" *\" else \"\",",
     "if (scenarioIsDominant(optionId)) \" *\" else \"\","),
    ("EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.values()[index], option)?.let(onSelect)",
     "optionId?.let(onSelect)"),
]
for old, new in replacements:
    if new not in s:
        if old not in s:
            raise SystemExit("ScenarioPicker expected expression missing: " + old)
        s = s.replace(old, new, 1)
# The apply-selection core also determines dominance from its typed selection snapshot.
old = """    val dominant = selectedIds.indexOfFirst { scenarioIsDominant(it) }
    val selectedIds = selected.mapIndexed { index, value ->
        EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.values()[index], value)
    }"""
new = """    val selectedIds = selected.mapIndexed { index, value ->
        EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.values()[index], value)
    }
    val dominant = selectedIds.indexOfFirst { scenarioIsDominant(it) }"""
if new not in s:
    if old not in s:
        raise SystemExit("ScenarioPicker typed selection block did not match")
    s = s.replace(old, new, 1)
picker.write_text(s, encoding="utf-8")

old = """    val dominant = selected.indexOfFirst { scenarioIsDominant(it) }
    val selectedOptionIds = selected.mapIndexed { index, option ->
        EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.values()[index], option)
    }"""
new = """    val selectedOptionIds = selected.mapIndexed { index, option ->
        EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.values()[index], option)
    }
    val dominant = selectedOptionIds.indexOfFirst { scenarioIsDominant(it) }"""
if new not in s:
    if old not in s:
        raise SystemExit("Apply-selection typed selection block did not match")
    s = s.replace(old, new, 1)
picker.write_text(s, encoding="utf-8")

s = tests.read_text(encoding="utf-8")
old_catalog = "assertEquals(EcgScenarioOptionId(group, option.removeSuffix(\"*\")), typed)"
new_catalog = "assertEquals(EcgScenarioOptionId(group, option.removeSuffix(\"*\"), option.endsWith(\"*\")), typed)"
if new_catalog not in s:
    if old_catalog not in s:
        raise SystemExit("Catalog identity assertion did not match")
    s = s.replace(old_catalog, new_catalog, 1)
    tests.write_text(s, encoding="utf-8")
old = """    fun dominantMarkerDoesNotChangeOptionIdentity() {
        assertEquals(
            EcgScenarioOptionId(EcgScenarioGroupId.RHYTHM, "Асистолия"),
            EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, "Асистолия*")
        )
    }
"""
new = """    fun dominantMarkerIsPreservedAsTypedSelectionMetadata() {
        val ordinary = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, "Синусовый ритм")
        val dominant = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, "Асистолия*")
        assertEquals("Асистолия", dominant?.legacyLabel)
        assertTrue(dominant?.isDominant == true)
        assertTrue(ordinary?.isDominant == false)
        assertEquals(
            EcgScenarioOptionId(EcgScenarioGroupId.RHYTHM, "Асистолия", true),
            dominant
        )
    }
"""
if new not in s:
    if old not in s:
        raise SystemExit("Dominant marker regression test did not match")
    tests.write_text(s.replace(old, new, 1), encoding="utf-8")

print("Migrated dominant-scenario selection metadata and picker logic to typed IDs")
