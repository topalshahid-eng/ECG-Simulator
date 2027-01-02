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
replace_once(models, '    val scenarioConduction: String = "",', '    val scenarioConduction: EcgScenarioOptionId? = null,', "typed conduction field")
replace_once(
    models,
    '        scenarioRhythm = scenarioRhythm?.takeIf { it.group == EcgScenarioGroupId.RHYTHM },',
    '        scenarioRhythm = scenarioRhythm?.takeIf { it.group == EcgScenarioGroupId.RHYTHM },\n'
    '        scenarioConduction = scenarioConduction?.takeIf { it.group == EcgScenarioGroupId.CONDUCTION },',
    "typed conduction group normalization",
)
replace_once(
    models,
    '    EcgScenarioGroupId.CONDUCTION -> scenarioConduction',
    '    EcgScenarioGroupId.CONDUCTION -> scenarioConduction?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty()',
    "conduction legacy projection",
)
replace_once(
    models,
    '        scenarioRhythm = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, stringAt(24, "")), scenarioConduction = stringAt(25, ""),',
    '        scenarioRhythm = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, stringAt(24, "")),\n'
    '        scenarioConduction = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, stringAt(25, "")),',
    "saved-state conduction migration",
)
replace_once(
    models,
    '        s.completeBlockVentricularRate, s.scenarioRhythm?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty(), s.scenarioConduction,',
    '        s.completeBlockVentricularRate, s.scenarioRhythm?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty(),\n'
    '        s.scenarioConduction?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty(),',
    "saved-state conduction encoding",
)
replace_once(
    models,
    '    if (group == EcgScenarioGroupId.RHYTHM) return scenarioRhythm\n'
    '        ?: EcgScenarioOptionId.fromLegacy(group, scenarioSelections(this).getOrNull(group.legacyIndex))',
    '    if (group == EcgScenarioGroupId.RHYTHM || group == EcgScenarioGroupId.CONDUCTION) {\n'
    '        val typed = if (group == EcgScenarioGroupId.RHYTHM) scenarioRhythm else scenarioConduction\n'
    '        return typed ?: EcgScenarioOptionId.fromLegacy(group, scenarioSelections(this).getOrNull(group.legacyIndex))\n'
    '    }',
    "typed rhythm and conduction group accessor",
)

selection = BASE / "EcgScenarioSelection.kt"
replace_once(
    selection,
    '    val conductionCandidate = settings.scenarioConduction.ifBlank {',
    '    val conductionCandidate = (settings.scenarioConduction?.let { it.legacyLabel + if (it.isDominant) "*" else "" } ?: "").ifBlank {',
    "conduction selection projection",
)
replace_once(
    selection,
    '        scenarioRhythm = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, selected[0]), scenarioConduction = selected[1], scenarioAxis = selected[2],',
    '        scenarioRhythm = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, selected[0]),\n'
    '        scenarioConduction = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, selected[1]), scenarioAxis = selected[2],',
    "typed conduction selection write",
)

adapters = BASE / "EcgScenarioEngineAdapters.kt"
replace_once(
    adapters,
    '    if (scenarioConduction.isNotBlank() && scenarioConduction in supportedConductionOptions) return scenarioConduction',
    '    val selectedConduction = scenarioConduction?.legacyLabel\n'
    '    if (!selectedConduction.isNullOrBlank() && selectedConduction in supportedConductionOptions) return selectedConduction',
    "effective conduction typed read",
)

persistence = BASE / "EcgScenarioPersistence.kt"
replace_once(
    persistence,
    '                    scenarioConduction = o.optString("scenarioConduction", ""),',
    '                    scenarioConduction = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, o.optString("scenarioConduction", "")),',
    "JSON legacy conduction migration",
)
replace_once(
    persistence,
    'put("scenarioConduction", s.scenarioConduction);',
    'put("scenarioConduction", s.scenarioConduction?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty());',
    "JSON typed conduction serialization",
)

# Existing tests now construct typed identities at the state boundary.
ids = TESTS / "EcgScenarioOptionIdTest.kt"
replace_all(ids, 'scenarioConduction = "AV-блокада I",', 'scenarioConduction = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, "AV-блокада I"),', 3)
replace_all(ids, 'scenarioConduction = "unknown legacy conduction"', 'scenarioConduction = null', 1)
replace_all(
    ids,
    '        assertNull(settings.selectedScenarioOptionId(EcgScenarioGroupId.CONDUCTION))',
    '        assertEquals("Без блокады", settings.selectedScenarioOptionId(EcgScenarioGroupId.CONDUCTION)?.legacyLabel)\n'
    '        assertNull(EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, "unknown legacy conduction"))',
    1
)

conflicts = TESTS / "ScenarioConflictMatrixTest.kt"
replace_all(conflicts, 'tachyWithFirstDegree.scenarioConduction)', 'tachyWithFirstDegree.scenarioConduction?.legacyLabel)', 1)
replace_all(conflicts, 'combined.scenarioConduction)', 'combined.scenarioConduction?.legacyLabel)', 1)

saver = TESTS / "EcgSettingsSaverTest.kt"
replace_all(saver, 'assertEquals("БЛНПГ", extended.scenarioConduction)', 'assertEquals(EcgScenarioOptionId(EcgScenarioGroupId.CONDUCTION, "БЛНПГ"), extended.scenarioConduction)', 1)

roundtrip = TESTS / "EcgSettingsSaverRoundTripTest.kt"
replace_all(roundtrip, 'scenarioConduction = "БПНПГ",', 'scenarioConduction = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, "БПНПГ"),', 1)

cache = TESTS / "EcgWaveformCacheIdentityLifecycleTest.kt"
replace_all(cache, 'base.copy(scenarioConduction = "AV-блокада I")', 'base.copy(scenarioConduction = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, "AV-блокада I"))', 1)

rendered = TESTS / "EcgRenderedMorphologyTest.kt"
replace_all(
    rendered,
    'scenarioConduction = "AV-диссоциация с захватом (capture beats)",',
    'scenarioConduction = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, "AV-диссоциация с захватом (capture beats)"),',
    1
)

bundle = TESTS / "BundleBranchMorphologyTest.kt"
replace_all(
    bundle,
    'scenarioConduction = "Блокада левой передней + БПНПГ"',
    'scenarioConduction = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, "Блокада левой передней + БПНПГ")',
    1
)
replace_all(
    bundle,
    'scenarioConduction = "Блокада левой задней + БПНПГ"',
    'scenarioConduction = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, "Блокада левой задней + БПНПГ")',
    1
)

fusion = TESTS / "AvDissociationFusionBeatTest.kt"
replace_all(
    fusion,
    'scenarioConduction = label,',
    'scenarioConduction = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, label),',
    2
)
replace_all(
    fusion,
    'settings.copy(scenarioConduction = "AV-диссоциация")',
    'settings.copy(scenarioConduction = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, "AV-диссоциация"))',
    1
)

capture = TESTS / "AvDissociationCaptureBeatTest.kt"
replace_all(
    capture,
    'scenarioConduction = captureLabel,',
    'scenarioConduction = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, captureLabel),',
    1
)
replace_all(
    capture,
    'scenarioConduction = "AV-диссоциация",',
    'scenarioConduction = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, "AV-диссоциация"),',
    1
)

new_test = TESTS / "EcgScenarioConductionTypedStateTest.kt"
if new_test.exists():
    raise SystemExit("EcgScenarioConductionTypedStateTest.kt already exists")
new_test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class EcgScenarioConductionTypedStateTest {
    private fun legacySavedValues(conductionLabel: String): List<Any?> = listOf(
        72f, 160f, 90f, 380f, 0f, 10f, 25, 60f,
        "Синусовый ритм", "Без дополнительных изменений", "DDD",
        70f, 150f, 250f, 250f, 3f, 3f, 3.5f, 3.5f,
        1f, 1f, 1f, 80f, 40f, "", conductionLabel
    )

    @Test
    fun legacySavedStateConductionLabelMigratesToTypedIdentity() {
        val restored = restoreEcgSettings(legacySavedValues("AV-блокада I"))
        assertEquals(EcgScenarioOptionId(EcgScenarioGroupId.CONDUCTION, "AV-блокада I"), restored.scenarioConduction)
    }

    @Test
    fun unknownLegacyConductionIsNotGuessed() {
        assertNull(EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, "unknown legacy conduction"))
    }

    @Test
    fun typedConductionSelectionRemainsTypedAndDrivesEffectiveConduction() {
        val option = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, "AV-диссоциация с захватом (capture beats)")!!
        val selected = applyScenarioSelection(EcgSettings(), option)
        assertEquals(option, selected.scenarioConduction)
        assertEquals(option.legacyLabel, selected.effectiveConduction())
        assertEquals(option.legacyLabel, scenarioSelections(selected)[1])
    }
}
""")

build = BUILD.read_text()
if 'versionCode = 370' not in build or 'versionName = "1.1.260"' not in build:
    raise SystemExit("Expected source version 1.1.260/370")
BUILD.write_text(build.replace("versionCode = 370", "versionCode = 371", 1).replace(
    'versionName = "1.1.260"', 'versionName = "1.1.261"', 1
))

for path in (models, selection, persistence, adapters):
    content = path.read_text()
    if 'scenarioConduction.isBlank()' in content or 'scenarioConduction.ifBlank' in content or 'scenarioConduction.isNotBlank()' in content:
        raise SystemExit(f"Legacy String operation remains in {path.name}")

print("Migrated scenarioConduction to EcgScenarioOptionId; preserved saved-state/JSON string labels at boundaries; version 1.1.261/371.")
