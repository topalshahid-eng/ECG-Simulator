from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
test_path = root / "app/src/test/java/com/example/ecgsimulator/EcgRhythmKeysTest.kt"

if test_path.exists():
    raise SystemExit("EcgRhythmKeysTest.kt already exists; refusing to overwrite.")

test_path.parent.mkdir(parents=True, exist_ok=True)
test_path.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class EcgRhythmKeysTest {
    @Test
    fun persistedRhythmLabelsRemainBackwardCompatible() {
        assertEquals("Синусовый ритм", EcgRhythmKeys.SINUS)
        assertEquals("Асистолия", EcgRhythmKeys.ASYSTOLE)
        assertEquals("Асистолия с зубцами P", EcgRhythmKeys.ASYSTOLE_WITH_P_WAVES)
        assertEquals("Фибрилляция желудочков", EcgRhythmKeys.VENTRICULAR_FIBRILLATION)
        assertEquals("Трепетание желудочков", EcgRhythmKeys.VENTRICULAR_FLUTTER)
        assertEquals("Фибрилляция предсердий", EcgRhythmKeys.ATRIAL_FIBRILLATION)
        assertEquals("Трепетание предсердий", EcgRhythmKeys.ATRIAL_FLUTTER)
        assertEquals("Предсердная стимуляция", EcgRhythmKeys.ATRIAL_PACING)
        assertEquals("Желудочковая стимуляция", EcgRhythmKeys.VENTRICULAR_PACING)
        assertEquals("Двухкамерная стимуляция", EcgRhythmKeys.DUAL_CHAMBER_PACING)
        assertEquals("AV-блокада III", EcgRhythmKeys.AV_BLOCK_III)
        assertEquals("AV-блокада II — Mobitz I", EcgRhythmKeys.MOBITZ_I)
        assertEquals("AV-блокада II — Mobitz II", EcgRhythmKeys.MOBITZ_II)
        assertEquals("Предсердная экстрасистолия", EcgRhythmKeys.ATRIAL_PREMATURE_BEAT)
        assertEquals("Желудочковая экстрасистолия", EcgRhythmKeys.VENTRICULAR_PREMATURE_BEAT)
        assertEquals("ЖТ", EcgRhythmKeys.VENTRICULAR_TACHYCARDIA)
        assertEquals("Полиморфная ЖТ (torsades)", EcgRhythmKeys.TORSADES)
        assertEquals("Ускоренный идиовентрикулярный ритм", EcgRhythmKeys.AIVR)
    }

    @Test
    fun rhythmKeyValuesAreUnique() {
        val values = listOf(
            EcgRhythmKeys.SINUS,
            EcgRhythmKeys.ASYSTOLE,
            EcgRhythmKeys.ASYSTOLE_WITH_P_WAVES,
            EcgRhythmKeys.VENTRICULAR_FIBRILLATION,
            EcgRhythmKeys.VENTRICULAR_FLUTTER,
            EcgRhythmKeys.ATRIAL_FIBRILLATION,
            EcgRhythmKeys.ATRIAL_FLUTTER,
            EcgRhythmKeys.ATRIAL_PACING,
            EcgRhythmKeys.VENTRICULAR_PACING,
            EcgRhythmKeys.DUAL_CHAMBER_PACING,
            EcgRhythmKeys.AV_BLOCK_III,
            EcgRhythmKeys.MOBITZ_I,
            EcgRhythmKeys.MOBITZ_II,
            EcgRhythmKeys.ATRIAL_PREMATURE_BEAT,
            EcgRhythmKeys.VENTRICULAR_PREMATURE_BEAT,
            EcgRhythmKeys.VENTRICULAR_TACHYCARDIA,
            EcgRhythmKeys.TORSADES,
            EcgRhythmKeys.AIVR
        )
        assertEquals(values.size, values.toSet().size)
    }

    @Test
    fun everyCentralizedRhythmKeyRemainsInTheSupportedRhythmCatalog() {
        assertTrue(supportedRhythms.containsAll(listOf(
            EcgRhythmKeys.SINUS,
            EcgRhythmKeys.ASYSTOLE,
            EcgRhythmKeys.ASYSTOLE_WITH_P_WAVES,
            EcgRhythmKeys.VENTRICULAR_FIBRILLATION,
            EcgRhythmKeys.VENTRICULAR_FLUTTER,
            EcgRhythmKeys.ATRIAL_FIBRILLATION,
            EcgRhythmKeys.ATRIAL_FLUTTER,
            EcgRhythmKeys.ATRIAL_PACING,
            EcgRhythmKeys.VENTRICULAR_PACING,
            EcgRhythmKeys.DUAL_CHAMBER_PACING,
            EcgRhythmKeys.AV_BLOCK_III,
            EcgRhythmKeys.MOBITZ_I,
            EcgRhythmKeys.MOBITZ_II,
            EcgRhythmKeys.ATRIAL_PREMATURE_BEAT,
            EcgRhythmKeys.VENTRICULAR_PREMATURE_BEAT,
            EcgRhythmKeys.VENTRICULAR_TACHYCARDIA,
            EcgRhythmKeys.TORSADES,
            EcgRhythmKeys.AIVR
        )))
    }
}
""", encoding="utf-8")

print("Added backward-compatibility tests for all centralized rhythm keys.")
