from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
source = root / "app/src/main/java/com/example/ecgsimulator/EcgRhythmKeys.kt"
test = root / "app/src/test/java/com/example/ecgsimulator/EcgRhythmIdTest.kt"

if not source.exists():
    raise SystemExit(f"Required source file not found: {source}")

text = source.read_text(encoding="utf-8")
marker = "internal enum class EcgRhythmId("
if marker not in text:
    text += """

// Typed domain identity for the rhythm keys already used by the engine.
// Legacy Russian labels remain the persistence and UI contract for this
// incremental migration, so existing saved states are not rewritten.
internal enum class EcgRhythmId(val legacyLabel: String) {
    SINUS(EcgRhythmKeys.SINUS),
    ASYSTOLE(EcgRhythmKeys.ASYSTOLE),
    ASYSTOLE_WITH_P_WAVES(EcgRhythmKeys.ASYSTOLE_WITH_P_WAVES),
    VENTRICULAR_FIBRILLATION(EcgRhythmKeys.VENTRICULAR_FIBRILLATION),
    VENTRICULAR_FLUTTER(EcgRhythmKeys.VENTRICULAR_FLUTTER),
    ATRIAL_FIBRILLATION(EcgRhythmKeys.ATRIAL_FIBRILLATION),
    ATRIAL_FLUTTER(EcgRhythmKeys.ATRIAL_FLUTTER),
    ATRIAL_PACING(EcgRhythmKeys.ATRIAL_PACING),
    VENTRICULAR_PACING(EcgRhythmKeys.VENTRICULAR_PACING),
    DUAL_CHAMBER_PACING(EcgRhythmKeys.DUAL_CHAMBER_PACING),
    AV_BLOCK_III(EcgRhythmKeys.AV_BLOCK_III),
    MOBITZ_I(EcgRhythmKeys.MOBITZ_I),
    MOBITZ_II(EcgRhythmKeys.MOBITZ_II),
    ATRIAL_PREMATURE_BEAT(EcgRhythmKeys.ATRIAL_PREMATURE_BEAT),
    VENTRICULAR_PREMATURE_BEAT(EcgRhythmKeys.VENTRICULAR_PREMATURE_BEAT),
    VENTRICULAR_TACHYCARDIA(EcgRhythmKeys.VENTRICULAR_TACHYCARDIA),
    TORSADES(EcgRhythmKeys.TORSADES),
    AIVR(EcgRhythmKeys.AIVR);

    companion object {
        fun fromLegacy(value: String?): EcgRhythmId? {
            val normalized = value?.removeSuffix("*")?.trim() ?: return null
            return values().firstOrNull { it.legacyLabel == normalized }
        }
    }
}
"""
    source.write_text(text, encoding="utf-8")

if test.exists():
    raise SystemExit("EcgRhythmIdTest.kt already exists; refusing to overwrite.")

test.parent.mkdir(parents=True, exist_ok=True)
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class EcgRhythmIdTest {
    @Test
    fun everyTypedRhythmRoundTripsThroughItsLegacyLabel() {
        EcgRhythmId.values().forEach { id ->
            assertEquals(id, EcgRhythmId.fromLegacy(id.legacyLabel))
        }
    }

    @Test
    fun typedRhythmLabelsAreUnique() {
        val labels = EcgRhythmId.values().map { it.legacyLabel }
        assertEquals(labels.size, labels.toSet().size)
    }

    @Test
    fun unknownAndBlankLegacyValuesDoNotSilentlyBecomeAnotherRhythm() {
        assertNull(EcgRhythmId.fromLegacy(null))
        assertNull(EcgRhythmId.fromLegacy(""))
        assertNull(EcgRhythmId.fromLegacy("неизвестный сценарий"))
    }

    @Test
    fun legacyScenarioMarkerIsIgnoredOnlyForIdentityLookup() {
        assertEquals(EcgRhythmId.SINUS, EcgRhythmId.fromLegacy("Синусовый ритм*"))
        assertEquals("Синусовый ритм", EcgRhythmId.SINUS.legacyLabel)
    }

    @Test
    fun typedKeysRemainCompatibleWithTheExistingSupportedRhythmCatalog() {
        assertTrue(supportedRhythms.containsAll(EcgRhythmId.values().map { it.legacyLabel }))
    }
}
""", encoding="utf-8")

print("Added typed rhythm identities and backward-compatibility regression tests.")
