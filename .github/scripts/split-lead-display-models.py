from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
source_path = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
target_path = root / "app/src/main/java/com/example/ecgsimulator/EcgLeadDisplayModels.kt"

source = source_path.read_text(encoding="utf-8")
if target_path.exists():
    raise SystemExit("EcgLeadDisplayModels.kt already exists; refusing to overwrite.")

old = """    val activeLeadSet = when (leadDisplayMode) {
        "right" -> listOf("I", "II", "III", "aVR", "aVL", "aVF", "V1", "V2", "V3R", "V4R", "V5R", "V6R")
        "dorsal" -> listOf("II", "III", "aVF", "V1", "V2", "V3", "V6", "V7", "V8", "V9", "V3R", "V4R")
        else -> standardLeads
    }
"""
if source.count(old) != 1:
    raise SystemExit("Expected exactly one activeLeadSet selection block; source was not changed.")

source = source.replace(old, "    val activeLeadSet = leadsForDisplayMode(leadDisplayMode)\n", 1)
source_path.write_text(source, encoding="utf-8")

target_path.write_text("""package com.example.ecgsimulator

// Centralized lead-set selection for the monitor's standard, right-sided and
// dorsal display layouts. The lead order is intentionally unchanged.
internal fun leadsForDisplayMode(mode: String): List<String> = when (mode) {
    "right" -> listOf("I", "II", "III", "aVR", "aVL", "aVF", "V1", "V2", "V3R", "V4R", "V5R", "V6R")
    "dorsal" -> listOf("II", "III", "aVF", "V1", "V2", "V3", "V6", "V7", "V8", "V9", "V3R", "V4R")
    else -> standardLeads
}
""", encoding="utf-8")
print("Extracted lead display mode selection to EcgLeadDisplayModels.kt")

test_path = root / "app/src/test/java/com/example/ecgsimulator/EcgLeadDisplayModelsTest.kt"
if test_path.exists():
    raise SystemExit("EcgLeadDisplayModelsTest.kt already exists; refusing to overwrite.")
test_path.parent.mkdir(parents=True, exist_ok=True)
test_path.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Test

class EcgLeadDisplayModelsTest {
    @Test
    fun standardModeKeepsTheTwelveLeadOrder() {
        assertEquals(
            listOf("I", "II", "III", "aVR", "aVL", "aVF", "V1", "V2", "V3", "V4", "V5", "V6"),
            leadsForDisplayMode("standard")
        )
    }

    @Test
    fun rightSidedModeKeepsItsTwelveLeadOrder() {
        assertEquals(
            listOf("I", "II", "III", "aVR", "aVL", "aVF", "V1", "V2", "V3R", "V4R", "V5R", "V6R"),
            leadsForDisplayMode("right")
        )
    }

    @Test
    fun dorsalModeKeepsItsTwelveLeadOrder() {
        assertEquals(
            listOf("II", "III", "aVF", "V1", "V2", "V3", "V6", "V7", "V8", "V9", "V3R", "V4R"),
            leadsForDisplayMode("dorsal")
        )
    }

    @Test
    fun unknownModeFallsBackToStandardLeads() {
        assertEquals(standardLeads, leadsForDisplayMode("unknown"))
        assertEquals(standardLeads, leadsForDisplayMode(""))
    }
}
""", encoding="utf-8")
print("Added regression tests for standard, right-sided, dorsal and fallback lead layouts.")

# Centralize the most frequently used rhythm identifiers without changing
# their persisted Russian values or the scenario JSON format.
models_path = root / "app/src/main/java/com/example/ecgsimulator/EcgModels.kt"
engine_path = root / "app/src/main/java/com/example/ecgsimulator/EcgEngine.kt"
keys_path = root / "app/src/main/java/com/example/ecgsimulator/EcgRhythmKeys.kt"
if keys_path.exists():
    raise SystemExit("EcgRhythmKeys.kt already exists; refusing to overwrite.")

rhythm_keys = {
    "SINUS": "Синусовый ритм",
    "ASYSTOLE": "Асистолия",
    "ASYSTOLE_WITH_P_WAVES": "Асистолия с зубцами P",
    "VENTRICULAR_FIBRILLATION": "Фибрилляция желудочков",
    "VENTRICULAR_FLUTTER": "Трепетание желудочков",
    "ATRIAL_FIBRILLATION": "Фибрилляция предсердий",
    "ATRIAL_FLUTTER": "Трепетание предсердий",
    "ATRIAL_PACING": "Предсердная стимуляция",
    "VENTRICULAR_PACING": "Желудочковая стимуляция",
    "DUAL_CHAMBER_PACING": "Двухкамерная стимуляция",
    "AV_BLOCK_III": "AV-блокада III",
    "MOBITZ_I": "AV-блокада II — Mobitz I",
    "MOBITZ_II": "AV-блокада II — Mobitz II",
    "ATRIAL_PREMATURE_BEAT": "Предсердная экстрасистолия",
    "VENTRICULAR_PREMATURE_BEAT": "Желудочковая экстрасистолия",
    "VENTRICULAR_TACHYCARDIA": "ЖТ",
    "TORSADES": "Полиморфная ЖТ (torsades)",
    "AIVR": "Ускоренный идиовентрикулярный ритм",
}
keys_source = "package com.example.ecgsimulator\\n\\n// Stable domain identifiers; persisted/display values remain backward-compatible.\\ninternal object EcgRhythmKeys {\\n" + "".join(
    f'    const val {name} = "{value}"\\n' for name, value in rhythm_keys.items()
) + "}\\n"
keys_path.write_text(keys_source, encoding="utf-8")

for source_path in (models_path, engine_path):
    source = source_path.read_text(encoding="utf-8")
    for name, value in rhythm_keys.items():
        source = source.replace(f'"{value}"', f"EcgRhythmKeys.{name}")
    source_path.write_text(source, encoding="utf-8")
print("Centralized stable rhythm identifiers in EcgRhythmKeys.kt")
