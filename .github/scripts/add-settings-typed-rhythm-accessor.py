from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
models = root / "app/src/main/java/com/example/ecgsimulator/EcgModels.kt"
test = root / "app/src/test/java/com/example/ecgsimulator/EcgSettingsTypedRhythmTest.kt"

if not models.exists():
    raise SystemExit(f"Required source file not found: {models}")

source = models.read_text(encoding="utf-8")
marker = "internal fun EcgSettings.selectedRhythmIdOrNull(): EcgRhythmId? {"
if marker not in source:
    anchor = "internal fun safeSavedFloat("
    if anchor not in source:
        raise SystemExit("Could not locate stable insertion point in EcgModels.kt")
    adapter = """// Typed read-only view over the legacy scenario fields. The saved String
// contract remains unchanged while engine call sites migrate incrementally.
internal fun EcgSettings.selectedRhythmIdOrNull(): EcgRhythmId? {
    val selected = scenarioRhythm.removeSuffix("*").ifBlank { rhythm }
    return EcgRhythmId.fromLegacy(selected)
}

"""
    source = source.replace(anchor, adapter + anchor, 1)
    models.write_text(source, encoding="utf-8")

if test.exists():
    raise SystemExit("EcgSettingsTypedRhythmTest.kt already exists; refusing to overwrite.")

test.parent.mkdir(parents=True, exist_ok=True)
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class EcgSettingsTypedRhythmTest {
    @Test
    fun selectedScenarioRhythmHasPriorityOverBaseRhythm() {
        val settings = EcgSettings(
            rhythm = EcgRhythmKeys.SINUS,
            scenarioRhythm = EcgRhythmKeys.ATRIAL_FIBRILLATION
        )
        assertEquals(EcgRhythmId.ATRIAL_FIBRILLATION, settings.selectedRhythmIdOrNull())
    }

    @Test
    fun emptyScenarioSelectionFallsBackToBaseRhythm() {
        val settings = EcgSettings(rhythm = EcgRhythmKeys.SINUS)
        assertEquals(EcgRhythmId.SINUS, settings.selectedRhythmIdOrNull())
    }

    @Test
    fun educationalScenarioMarkerDoesNotChangeTypedIdentity() {
        val settings = EcgSettings(scenarioRhythm = EcgRhythmKeys.SINUS + "*")
        assertEquals(EcgRhythmId.SINUS, settings.selectedRhythmIdOrNull())
    }

    @Test
    fun unsupportedLegacyRhythmRemainsUnmappedInsteadOfBeingMisclassified() {
        val settings = EcgSettings(rhythm = "Наджелудочковая тахикардия")
        assertNull(settings.selectedRhythmIdOrNull())
    }
}
""", encoding="utf-8")

print("Added a backward-compatible typed rhythm accessor and focused regression tests.")
