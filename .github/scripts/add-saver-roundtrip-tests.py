from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
test_path = root / "app/src/test/java/com/example/ecgsimulator/EcgSettingsSaverRoundTripTest.kt"

if test_path.exists():
    raise SystemExit("EcgSettingsSaverRoundTripTest.kt already exists; refusing to overwrite.")

test_path.parent.mkdir(parents=True, exist_ok=True)
test_path.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Test
import androidx.compose.runtime.saveable.SaverScope

class EcgSettingsSaverRoundTripTest {
    @Test
    fun settingsSaverPreservesEveryFieldAcrossSaveAndRestore() {
        val original = EcgSettings(
            heartRate = 104f,
            pr = 188f,
            qrs = 116f,
            qt = 412f,
            st = 1.2f,
            gain = 20f,
            speed = 50,
            axis = -45f,
            rhythm = EcgRhythmKeys.MOBITZ_II,
            finding = "БЛНПГ",
            pacingMode = "VVI",
            pacingRate = 82f,
            pacingAvDelay = 170f,
            pacingPvarp = 280f,
            pacingVrp = 300f,
            atrialSensitivity = 2.2f,
            ventricularSensitivity = 4.1f,
            atrialOutputAmplitude = 2.8f,
            ventricularOutputAmplitude = 4.6f,
            pAmplitudeScale = 1.3f,
            qrsWidthScale = 1.4f,
            tAmplitudeScale = 0.8f,
            completeBlockAtrialRate = 92f,
            completeBlockVentricularRate = 48f,
            scenarioRhythm = "Тахикардия*",
            scenarioConduction = "БПНПГ",
            scenarioAxis = "Отклонение ЭОС вправо",
            scenarioMorphology = "ИМпST нижний",
            scenarioElectrolyte = "Гиперкалиемия — умеренная",
            scenarioPacing = "VVI"
        )

        val scope = object : SaverScope {
            override fun canBeSaved(value: Any): Boolean = true
        }
        val encoded = with(EcgSettingsSaver) { scope.run { save(original) } }
        assertNotNull("Saver must encode settings", encoded)
        val restored = EcgSettingsSaver.restore(encoded!!)
        assertEquals("Restored settings must match the saved settings", original, restored)
    }

    @Test
    fun displayStyleSaverRoundTripsBothSupportedModes() {
        for (style in DisplayStyle.values()) {
            val scope = object : SaverScope {
                override fun canBeSaved(value: Any): Boolean = true
            }
            val encoded = with(DisplayStyleSaver) { scope.run { save(style) } }
            assertNotNull(encoded)
            assertEquals(style, DisplayStyleSaver.restore(encoded!!))
        }
    }

    @Test
    fun displayStyleSaverRejectsUnknownPersistedValues() {
        assertNull(DisplayStyleSaver.restore("UNKNOWN_STYLE"))
    }
}
""", encoding="utf-8")

print("Added round-trip tests for settings and display-style savers.")
