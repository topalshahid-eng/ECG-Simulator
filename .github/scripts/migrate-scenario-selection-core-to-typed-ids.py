from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
picker = root / "app/src/main/java/com/example/ecgsimulator/ScenarioPicker.kt"
tests = root / "app/src/test/java/com/example/ecgsimulator/ScenarioConflictMatrixTest.kt"

s = picker.read_text(encoding="utf-8")
old = """// Typed UI/domain entry point; the legacy overload remains for saved-state and tests.
internal fun applyScenarioSelection(settings: EcgSettings, option: EcgScenarioOptionId): EcgSettings =
    applyScenarioSelection(settings, option.group.legacyIndex, option.legacyLabel)

internal fun applyScenarioSelection(settings: EcgSettings, group: Int, value: String): EcgSettings {
"""
new = """// Typed domain entry point. All selection behavior is implemented against stable group/option IDs.
internal fun applyScenarioSelection(settings: EcgSettings, option: EcgScenarioOptionId): EcgSettings {
    val group = option.group.legacyIndex
    val value = option.legacyLabel
"""
if new not in s:
    if old not in s:
        raise SystemExit("Typed/legacy applyScenarioSelection entry points did not match")
    s = s.replace(old, new, 1)

marker = "private val scenarioTranslations = mapOf("
adapter = """// Compatibility adapter for older callers and saved-state labels.
internal fun applyScenarioSelection(settings: EcgSettings, group: Int, value: String): EcgSettings {
    if (group !in EcgScenarioGroupId.values().indices) return settings
    val normalized = if (group == EcgScenarioGroupId.PACING.legacyIndex) {
        mapOf(
            "AAI" to "Предсердная стимуляция (AAI)",
            "VVI" to "Желудочковая стимуляция (VVI)",
            "DDD" to "Двухкамерная стимуляция (DDD)",
            "DDI" to "Двухкамерная стимуляция (DDI)",
            "AOO" to "Асинхронная предсердная (AOO)",
            "VOO" to "Асинхронная желудочковая (VOO)"
        )[value] ?: value
    } else value
    val option = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.values()[group], normalized)
        ?: return settings
    return applyScenarioSelection(settings, option)
}

"""
if adapter not in s:
    if marker not in s:
        raise SystemExit("Scenario translation insertion point not found")
    s = s.replace(marker, adapter + marker, 1)
picker.write_text(s, encoding="utf-8")

t = tests.read_text(encoding="utf-8")
test = """    @Test fun typedScenarioSelectionMatchesLegacyAdapterAcrossTheCatalog() {
        scenarioGroups.forEachIndexed { groupIndex, group ->
            group.options.forEach { label ->
                val option = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.values()[groupIndex], label)
                assertTrue("Missing typed option for $label", option != null)
                assertEquals(
                    "Typed/legacy selection mismatch for group $groupIndex: $label",
                    applyScenarioSelection(EcgSettings(), groupIndex, label),
                    applyScenarioSelection(EcgSettings(), option!!)
                )
            }
        }
    }

"""
if "typedScenarioSelectionMatchesLegacyAdapterAcrossTheCatalog" not in t:
    anchor = "    @Test fun selectionsPersistInSettingsAndLegacyRhythmsMigrate() {"
    if anchor not in t:
        raise SystemExit("Scenario selection test insertion point not found")
    t = t.replace(anchor, test + anchor, 1)
    tests.write_text(t, encoding="utf-8")

print("Moved scenario-selection implementation to typed option IDs; retained legacy adapter and added catalog-wide parity test")
