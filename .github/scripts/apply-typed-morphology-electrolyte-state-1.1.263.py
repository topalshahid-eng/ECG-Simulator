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

models = BASE / "EcgModels.kt"
replace_once(models, '    val scenarioMorphology: String = "",', '    val scenarioMorphology: EcgScenarioOptionId? = null,', "typed morphology field")
replace_once(models, '    val scenarioElectrolyte: String = "",', '    val scenarioElectrolyte: EcgScenarioOptionId? = null,', "typed electrolyte field")
replace_once(
    models,
    '        scenarioAxis = scenarioAxis?.takeIf { it.group == EcgScenarioGroupId.AXIS },',
    '        scenarioAxis = scenarioAxis?.takeIf { it.group == EcgScenarioGroupId.AXIS },\n'
    '        scenarioMorphology = scenarioMorphology?.takeIf { it.group == EcgScenarioGroupId.MORPHOLOGY },\n'
    '        scenarioElectrolyte = scenarioElectrolyte?.takeIf { it.group == EcgScenarioGroupId.ELECTROLYTE },',
    "typed morphology and electrolyte group normalization",
)
replace_once(
    models,
    '    EcgScenarioGroupId.MORPHOLOGY -> scenarioMorphology',
    '    EcgScenarioGroupId.MORPHOLOGY -> scenarioMorphology?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty()',
    "morphology legacy projection",
)
replace_once(
    models,
    '    EcgScenarioGroupId.ELECTROLYTE -> scenarioElectrolyte',
    '    EcgScenarioGroupId.ELECTROLYTE -> scenarioElectrolyte?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty()',
    "electrolyte legacy projection",
)
replace_once(
    models,
    '        scenarioAxis = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.AXIS, stringAt(26, "")), scenarioMorphology = stringAt(27, ""),\n'
    '        scenarioElectrolyte = stringAt(28, ""), scenarioPacing = stringAt(29, "")',
    '        scenarioAxis = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.AXIS, stringAt(26, "")),\n'
    '        scenarioMorphology = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.MORPHOLOGY, stringAt(27, "")),\n'
    '        scenarioElectrolyte = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.ELECTROLYTE, stringAt(28, "")),\n'
    '        scenarioPacing = stringAt(29, "")',
    "saved-state morphology and electrolyte migration",
)
replace_once(
    models,
    '        s.scenarioAxis?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty(), s.scenarioMorphology, s.scenarioElectrolyte, s.scenarioPacing',
    '        s.scenarioAxis?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty(),\n'
    '        s.scenarioMorphology?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty(),\n'
    '        s.scenarioElectrolyte?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty(), s.scenarioPacing',
    "saved-state morphology and electrolyte encoding",
)
replace_once(
    models,
    '    if (group == EcgScenarioGroupId.RHYTHM || group == EcgScenarioGroupId.CONDUCTION || group == EcgScenarioGroupId.AXIS) {\n'
    '        val typed = when (group) {\n'
    '            EcgScenarioGroupId.RHYTHM -> scenarioRhythm\n'
    '            EcgScenarioGroupId.CONDUCTION -> scenarioConduction\n'
    '            else -> scenarioAxis\n'
    '        }',
    '    if (group == EcgScenarioGroupId.RHYTHM || group == EcgScenarioGroupId.CONDUCTION ||\n'
    '        group == EcgScenarioGroupId.AXIS || group == EcgScenarioGroupId.MORPHOLOGY ||\n'
    '        group == EcgScenarioGroupId.ELECTROLYTE\n'
    '    ) {\n'
    '        val typed = when (group) {\n'
    '            EcgScenarioGroupId.RHYTHM -> scenarioRhythm\n'
    '            EcgScenarioGroupId.CONDUCTION -> scenarioConduction\n'
    '            EcgScenarioGroupId.AXIS -> scenarioAxis\n'
    '            EcgScenarioGroupId.MORPHOLOGY -> scenarioMorphology\n'
    '            else -> scenarioElectrolyte\n'
    '        }',
    "typed first five scenario group accessor",
)

selection = BASE / "EcgScenarioSelection.kt"
replace_once(
    selection,
    '    val morphologyCandidate = settings.scenarioMorphology.ifBlank {',
    '    val morphologyCandidate = (settings.scenarioMorphology?.let { it.legacyLabel + if (it.isDominant) "*" else "" } ?: "").ifBlank {',
    "morphology selection projection",
)
replace_once(
    selection,
    '    val electrolyteCandidate = settings.scenarioElectrolyte.ifBlank {',
    '    val electrolyteCandidate = (settings.scenarioElectrolyte?.let { it.legacyLabel + if (it.isDominant) "*" else "" } ?: "").ifBlank {',
    "electrolyte selection projection",
)
replace_once(
    selection,
    '        scenarioAxis = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.AXIS, selected[2]),\n'
    '        scenarioMorphology = selected[3], scenarioElectrolyte = selected[4], scenarioPacing = selected[5]',
    '        scenarioAxis = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.AXIS, selected[2]),\n'
    '        scenarioMorphology = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.MORPHOLOGY, selected[3]),\n'
    '        scenarioElectrolyte = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.ELECTROLYTE, selected[4]),\n'
    '        scenarioPacing = selected[5]',
    "typed morphology and electrolyte selection write",
)

adapters = BASE / "EcgScenarioEngineAdapters.kt"
replace_once(
    adapters,
    '    if (scenarioMorphology.isNotBlank()) return scenarioMorphology.takeIf { it in supportedMorphologyOptions } ?: DEFAULT_MORPHOLOGY',
    '    val selectedMorphology = scenarioMorphology?.legacyLabel\n'
    '    if (!selectedMorphology.isNullOrBlank()) return selectedMorphology.takeIf { it in supportedMorphologyOptions } ?: DEFAULT_MORPHOLOGY',
    "effective morphology typed read",
)
replace_once(
    adapters,
    '    if (scenarioElectrolyte.isNotBlank()) return scenarioElectrolyte.takeIf { it in supportedElectrolyteOptions } ?: DEFAULT_ELECTROLYTES',
    '    val selectedElectrolyte = scenarioElectrolyte?.legacyLabel\n'
    '    if (!selectedElectrolyte.isNullOrBlank()) return selectedElectrolyte.takeIf { it in supportedElectrolyteOptions } ?: DEFAULT_ELECTROLYTES',
    "effective electrolyte typed read",
)

persistence = BASE / "EcgScenarioPersistence.kt"
replace_once(
    persistence,
    '                    scenarioMorphology = o.optString("scenarioMorphology", ""),',
    '                    scenarioMorphology = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.MORPHOLOGY, o.optString("scenarioMorphology", "")),',
    "JSON legacy morphology migration",
)
replace_once(
    persistence,
    '                    scenarioElectrolyte = o.optString("scenarioElectrolyte", ""),',
    '                    scenarioElectrolyte = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.ELECTROLYTE, o.optString("scenarioElectrolyte", "")),',
    "JSON legacy electrolyte migration",
)
replace_once(
    persistence,
    'put("scenarioMorphology", s.scenarioMorphology);',
    'put("scenarioMorphology", s.scenarioMorphology?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty());',
    "JSON typed morphology serialization",
)
replace_once(
    persistence,
    'put("scenarioElectrolyte", s.scenarioElectrolyte);',
    'put("scenarioElectrolyte", s.scenarioElectrolyte?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty());',
    "JSON typed electrolyte serialization",
)

ids = TESTS / "EcgScenarioOptionIdTest.kt"
replace_all(ids, 'scenarioMorphology = "БЛНПГ",', 'scenarioMorphology = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.MORPHOLOGY, "ИМпST передний"),', 1)
replace_all(ids, 'EcgSettings(scenarioMorphology = "БЛНПГ")', 'EcgSettings(scenarioMorphology = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.MORPHOLOGY, "БЛНПГ"))', 1)
replace_all(ids, 'scenarioMorphology = "ИМпST передний",', 'scenarioMorphology = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.MORPHOLOGY, "ИМпST передний"),', 1)
replace_all(ids, 'scenarioElectrolyte = "Гипокалиемия",', 'scenarioElectrolyte = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.ELECTROLYTE, "Гипокалиемия"),', 2)
replace_all(ids, 'scenarioMorphology = "ГЛЖ"', 'scenarioMorphology = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.MORPHOLOGY, "ГЛЖ")', 1)

saver = TESTS / "EcgSettingsSaverTest.kt"
replace_all(saver, 'assertEquals("ИМпST передний", extended.scenarioMorphology)', 'assertEquals(EcgScenarioOptionId(EcgScenarioGroupId.MORPHOLOGY, "ИМпST передний"), extended.scenarioMorphology)', 1)
replace_all(saver, 'assertEquals("Гипокалиемия", extended.scenarioElectrolyte)', 'assertEquals(EcgScenarioOptionId(EcgScenarioGroupId.ELECTROLYTE, "Гипокалиемия"), extended.scenarioElectrolyte)', 1)

roundtrip = TESTS / "EcgSettingsSaverRoundTripTest.kt"
replace_all(roundtrip, 'scenarioMorphology = "ИМпST нижний",', 'scenarioMorphology = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.MORPHOLOGY, "ИМпST нижний"),', 1)
replace_all(roundtrip, 'scenarioElectrolyte = "Гиперкалиемия — умеренная",', 'scenarioElectrolyte = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.ELECTROLYTE, "Гиперкалиемия — умеренная"),', 1)

cache = TESTS / "EcgWaveformCacheIdentityLifecycleTest.kt"
replace_all(cache, 'base.copy(scenarioMorphology = "БЛНПГ")', 'base.copy(scenarioMorphology = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.MORPHOLOGY, "ИМпST передний"))', 1)
replace_all(cache, 'base.copy(scenarioElectrolyte = "Гиперкалиемия")', 'base.copy(scenarioElectrolyte = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.ELECTROLYTE, "Гиперкалиемия — умеренная"))', 1)

new_test = TESTS / "EcgScenarioMorphologyElectrolyteTypedStateTest.kt"
if new_test.exists():
    raise SystemExit("EcgScenarioMorphologyElectrolyteTypedStateTest.kt already exists")
new_test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class EcgScenarioMorphologyElectrolyteTypedStateTest {
    private fun legacySavedValues(morphology: String, electrolyte: String): List<Any?> = listOf(
        72f, 160f, 90f, 380f, 0f, 10f, 25, 60f,
        "Синусовый ритм", "Без дополнительных изменений", "DDD",
        70f, 150f, 250f, 250f, 3f, 3f, 3.5f, 3.5f,
        1f, 1f, 1f, 80f, 40f, "", "", "", morphology, electrolyte
    )

    @Test
    fun legacySavedStateMorphologyAndElectrolyteMigrateToTypedIdentities() {
        val restored = restoreEcgSettings(legacySavedValues("ИМпST передний", "Гипокалиемия"))
        assertEquals(EcgScenarioOptionId(EcgScenarioGroupId.MORPHOLOGY, "ИМпST передний"), restored.scenarioMorphology)
        assertEquals(EcgScenarioOptionId(EcgScenarioGroupId.ELECTROLYTE, "Гипокалиемия"), restored.scenarioElectrolyte)
    }

    @Test
    fun unknownLegacyMorphologyAndElectrolyteAreNotGuessed() {
        assertNull(EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.MORPHOLOGY, "unknown morphology"))
        assertNull(EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.ELECTROLYTE, "unknown electrolyte"))
    }

    @Test
    fun typedSelectionsRemainTypedAndDriveEffectiveWaveformAdapters() {
        val morphology = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.MORPHOLOGY, "ИМпST передний")!!
        val electrolyte = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.ELECTROLYTE, "Гипокалиемия")!!
        val withMorphology = applyScenarioSelection(EcgSettings(), morphology)
        val selected = applyScenarioSelection(withMorphology, electrolyte)
        assertEquals(morphology, selected.scenarioMorphology)
        assertEquals(electrolyte, selected.scenarioElectrolyte)
        assertEquals("ИМпST передний", selected.effectiveMorphology())
        assertEquals("Гипокалиемия", selected.effectiveElectrolyte())
        assertEquals("ИМпST передний", scenarioSelections(selected)[3])
        assertEquals("Гипокалиемия", scenarioSelections(selected)[4])
    }
}
""")

build = BUILD.read_text()
if 'versionCode = 372' not in build or 'versionName = "1.1.262"' not in build:
    raise SystemExit("Expected source version 1.1.262/372")
BUILD.write_text(build.replace("versionCode = 372", "versionCode = 373", 1).replace(
    'versionName = "1.1.262"', 'versionName = "1.1.263"', 1
))

for path in (models, selection, persistence, adapters):
    content = path.read_text()
    if any(token in content for token in ("scenarioMorphology.isBlank()", "scenarioMorphology.ifBlank", "scenarioElectrolyte.isBlank()", "scenarioElectrolyte.ifBlank")):
        raise SystemExit(f"Legacy String operation remains in {path.name}")

print("Migrated morphology and electrolyte selection to typed IDs; preserved string labels at persistence boundaries; version 1.1.263/373.")
