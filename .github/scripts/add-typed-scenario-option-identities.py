from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
models = root / "app/src/main/java/com/example/ecgsimulator/EcgModels.kt"
test = root / "app/src/test/java/com/example/ecgsimulator/EcgScenarioOptionIdTest.kt"

if not models.exists():
    raise SystemExit(f"Required source file not found: {models}")

source = models.read_text(encoding="utf-8")
marker = "internal fun EcgSettings.selectedScenarioOptionIds(): List<EcgScenarioOptionId?> {"
if marker not in source:
    anchor = "internal fun safeSavedFloat("
    if anchor not in source:
        raise SystemExit("Could not locate stable insertion point in EcgModels.kt")
    adapter = """// Typed identity for all six scenario dimensions. The visible/persisted
// labels remain unchanged; unknown legacy values are deliberately unmapped.
internal enum class EcgScenarioGroupId(val legacyIndex: Int) {
    RHYTHM(0), CONDUCTION(1), AXIS(2), MORPHOLOGY(3), ELECTROLYTE(4), PACING(5);

    companion object {
        fun fromLegacyIndex(index: Int): EcgScenarioGroupId? =
            values().firstOrNull { it.legacyIndex == index }
    }
}

internal data class EcgScenarioOptionId(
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

internal fun EcgSettings.selectedScenarioOptionIds(): List<EcgScenarioOptionId?> {
    val selected = scenarioSelections(this)
    return EcgScenarioGroupId.values().map { group ->
        EcgScenarioOptionId.fromLegacy(group, selected.getOrNull(group.legacyIndex))
    }
}

"""
    source = source.replace(anchor, adapter + anchor, 1)
    models.write_text(source, encoding="utf-8")

if test.exists():
    raise SystemExit("EcgScenarioOptionIdTest.kt already exists; refusing to overwrite.")

test.parent.mkdir(parents=True, exist_ok=True)
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class EcgScenarioOptionIdTest {
    @Test
    fun allSixScenarioGroupsHaveStableTypedIdentities() {
        assertEquals(6, EcgScenarioGroupId.values().size)
        EcgScenarioGroupId.values().forEach { group ->
            assertEquals(group, EcgScenarioGroupId.fromLegacyIndex(group.legacyIndex))
        }
        assertNull(EcgScenarioGroupId.fromLegacyIndex(-1))
        assertNull(EcgScenarioGroupId.fromLegacyIndex(6))
    }

    @Test
    fun everyCatalogOptionCanBeResolvedWithoutChangingItsLegacyLabel() {
        EcgScenarioGroupId.values().forEach { group ->
            scenarioGroups[group.legacyIndex].options.forEach { option ->
                val typed = EcgScenarioOptionId.fromLegacy(group, option)
                assertEquals(EcgScenarioOptionId(group, option.removeSuffix("*")), typed)
            }
        }
    }

    @Test
    fun dominantMarkerDoesNotChangeOptionIdentity() {
        assertEquals(
            EcgScenarioOptionId(EcgScenarioGroupId.RHYTHM, "Асистолия"),
            EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, "Асистолия*")
        )
    }

    @Test
    fun unknownOptionDoesNotMapToAnUnrelatedCatalogEntry() {
        assertNull(EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, "неизвестная блокада"))
        assertNull(EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.AXIS, ""))
        assertNull(EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.PACING, null))
    }

    @Test
    fun settingsExposeTypedSelectionForEachScenarioDimension() {
        val ids = EcgSettings().selectedScenarioOptionIds()
        assertEquals(6, ids.size)
        assertTrue(ids.all { it != null })
        assertEquals(EcgScenarioGroupId.RHYTHM, ids[0]?.group)
        assertEquals(EcgScenarioGroupId.CONDUCTION, ids[1]?.group)
        assertEquals(EcgScenarioGroupId.AXIS, ids[2]?.group)
        assertEquals(EcgScenarioGroupId.MORPHOLOGY, ids[3]?.group)
        assertEquals(EcgScenarioGroupId.ELECTROLYTE, ids[4]?.group)
        assertEquals(EcgScenarioGroupId.PACING, ids[5]?.group)
    }
}
""", encoding="utf-8")

print("Added typed identities for all six scenario dimensions with legacy compatibility tests.")
