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

models = BASE / "EcgModels.kt"
replace_once(
    models,
    "    val selectedRhythm = settings.scenarioRhythm.removeSuffix(\"*\").ifBlank { settings.rhythm }",
    "    val selectedRhythm = settings.scenarioRhythm?.legacyLabel?.ifBlank { settings.rhythm } ?: settings.rhythm",
    "pacing rhythm selection",
)
replace_once(models, '    val scenarioRhythm: String = "",', '    val scenarioRhythm: EcgScenarioOptionId? = null,', "typed rhythm field")
replace_once(
    models,
    '        rhythm = rhythm.takeIf { it in supportedRhythms } ?: EcgRhythmKeys.SINUS,',
    '        rhythm = rhythm.takeIf { it in supportedRhythms } ?: EcgRhythmKeys.SINUS,\n        scenarioRhythm = scenarioRhythm?.takeIf { it.group == EcgScenarioGroupId.RHYTHM },',
    "typed rhythm group normalization",
)
replace_once(
    models,
    '// Typed read-only view over the legacy scenario fields. The saved String\n// contract remains unchanged while engine call sites migrate incrementally.',
    '// Rhythm selection is now a typed identity; the remaining five dimensions\n// are migrated independently to avoid a risky all-at-once state rewrite.',
    "typed state architecture comment",
)
replace_once(
    models,
    '    val selected = scenarioRhythm.removeSuffix("*").ifBlank { rhythm }',
    '    val selected = scenarioRhythm?.legacyLabel?.ifBlank { rhythm } ?: rhythm',
    "typed rhythm accessor",
)
replace_once(
    models,
    "    EcgScenarioGroupId.RHYTHM -> scenarioRhythm",
    '    EcgScenarioGroupId.RHYTHM -> scenarioRhythm?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty()',
    "rhythm legacy projection",
)
replace_once(
    models,
    '        scenarioRhythm = stringAt(24, ""), scenarioConduction = stringAt(25, ""),',
    '        scenarioRhythm = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, stringAt(24, "")), scenarioConduction = stringAt(25, ""),',
    "saved-state rhythm migration",
)
replace_once(
    models,
    '        s.completeBlockVentricularRate, s.scenarioRhythm, s.scenarioConduction,',
    '        s.completeBlockVentricularRate, s.scenarioRhythm?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty(), s.scenarioConduction,',
    "saved-state rhythm encoding",
)
replace_once(
    models,
    '    val stored = legacyScenarioValue(group)',
    '    if (group == EcgScenarioGroupId.RHYTHM) return scenarioRhythm\n        ?: EcgScenarioOptionId.fromLegacy(group, scenarioSelections(this).getOrNull(group.legacyIndex))\n    val stored = legacyScenarioValue(group)',
    "typed rhythm group accessor",
)
replace_once(
    models,
    '        scenarioRhythm = stringAt(24, ""), scenarioConduction = stringAt(25, ""),',
    '        scenarioRhythm = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, stringAt(24, "")), scenarioConduction = stringAt(25, ""),',
    "saved-state rhythm migration",
) if False else None

selection = BASE / "EcgScenarioSelection.kt"
replace_once(
    selection,
    '    val rhythmCandidate = settings.scenarioRhythm.ifBlank {',
    '    val rhythmCandidate = (settings.scenarioRhythm?.let { it.legacyLabel + if (it.isDominant) "*" else "" } ?: "").ifBlank {',
    "rhythm selection projection",
)
replace_once(
    selection,
    '        scenarioRhythm = selected[0], scenarioConduction = selected[1], scenarioAxis = selected[2],',
    '        scenarioRhythm = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, selected[0]), scenarioConduction = selected[1], scenarioAxis = selected[2],',
    "typed rhythm selection write",
)
replace_once(
    selection,
    '    if (group == 1 && value == "Без блокады" && settings.scenarioRhythm.isBlank() &&',
    '    if (group == 1 && value == "Без блокады" && settings.scenarioRhythm == null &&',
    "legacy AV block migration guard",
)

persistence = BASE / "EcgScenarioPersistence.kt"
replace_once(
    persistence,
    '                    scenarioRhythm = o.optString("scenarioRhythm", ""),',
    '                    scenarioRhythm = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, o.optString("scenarioRhythm", "")),',
    "JSON legacy rhythm migration",
)
replace_once(
    persistence,
    'put("scenarioRhythm", s.scenarioRhythm);',
    'put("scenarioRhythm", s.scenarioRhythm?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty());',
    "JSON typed rhythm serialization",
)

# Update tests to construct the typed identity rather than passing a raw string.
def replace_all(path: Path, old: str, new: str, expected: int | None = None) -> None:
    source = path.read_text()
    count = source.count(old)
    if count == 0 or (expected is not None and count != expected):
        raise SystemExit(f"{path.name}: expected {expected or 'at least one'} matches for {old!r}, found {count}")
    path.write_text(source.replace(old, new))

scenario_ids_test = TESTS / "EcgScenarioOptionIdTest.kt"
replace_all(scenario_ids_test, 'scenarioRhythm = "Синусовый ритм",', 'scenarioRhythm = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, "Синусовый ритм"),', 2)
replace_all(scenario_ids_test, 'scenarioRhythm = "unknown legacy rhythm",', 'scenarioRhythm = null,', 1)
replace_all(scenario_ids_test, 'scenarioRhythm = "unknown rhythm",', 'scenarioRhythm = null,', 1)
replace_all(
    scenario_ids_test,
    '        assertNull(settings.selectedScenarioOptionId(EcgScenarioGroupId.RHYTHM))\n',
    '        assertEquals("Синусовый ритм", settings.selectedScenarioOptionId(EcgScenarioGroupId.RHYTHM)?.legacyLabel)\n',
    1
)
replace_all(
    scenario_ids_test,
    '        assertEquals(false, mapped.containsKey(EcgScenarioGroupId.RHYTHM))\n',
    '        assertEquals("Синусовый ритм", mapped[EcgScenarioGroupId.RHYTHM]?.legacyLabel)\n',
    1
)

typed_rhythm_test = TESTS / "EcgSettingsTypedRhythmTest.kt"
replace_all(
    typed_rhythm_test,
    'scenarioRhythm = EcgRhythmKeys.ATRIAL_FIBRILLATION',
    'scenarioRhythm = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, EcgRhythmKeys.ATRIAL_FIBRILLATION)',
    1
)
replace_all(
    typed_rhythm_test,
    'scenarioRhythm = EcgRhythmKeys.SINUS + "*"',
    'scenarioRhythm = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, EcgRhythmKeys.SINUS + "*")',
    1
)

saver_test = TESTS / "EcgSettingsSaverTest.kt"
replace_all(
    saver_test,
    'assertEquals("Асистолия*", extended.scenarioRhythm)',
    'assertEquals(EcgScenarioOptionId(EcgScenarioGroupId.RHYTHM, "Асистолия", true), extended.scenarioRhythm)',
    1
)
replace_all(saver_test, 'assertEquals("", legacy.scenarioRhythm)', 'assertEquals(null, legacy.scenarioRhythm)', 1)

roundtrip_test = TESTS / "EcgSettingsSaverRoundTripTest.kt"
replace_all(
    roundtrip_test,
    'scenarioRhythm = "Тахикардия*",',
    'scenarioRhythm = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, "Тахикардия*"),',
    1
)

cache_test = TESTS / "EcgWaveformCacheIdentityLifecycleTest.kt"
replace_all(
    cache_test,
    'base.copy(scenarioRhythm = "Синусовый ритм")',
    'base.copy(scenarioRhythm = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, "Синусовый ритм"))',
    1
)

# Add explicit persistence-boundary coverage for old string JSON and typed round-tripping.
new_test = TESTS / "EcgScenarioRhythmTypedStateTest.kt"
if new_test.exists():
    raise SystemExit("EcgScenarioRhythmTypedStateTest.kt already exists")
new_test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class EcgScenarioRhythmTypedStateTest {
    private fun legacySavedValues(rhythmLabel: String): List<Any?> = listOf(
        72f, 160f, 90f, 380f, 0f, 10f, 25, 60f,
        "Синусовый ритм", "Без дополнительных изменений", "DDD",
        70f, 150f, 250f, 250f, 3f, 3f, 3.5f, 3.5f,
        1f, 1f, 1f, 80f, 40f, rhythmLabel
    )

    @Test
    fun legacySavedStateRhythmLabelMigratesToTypedIdentityAndKeepsDominance() {
        val restored = restoreEcgSettings(legacySavedValues("Асистолия*"))
        assertEquals(EcgScenarioOptionId(EcgScenarioGroupId.RHYTHM, "Асистолия", true), restored.scenarioRhythm)
    }

    @Test
    fun unknownLegacyRhythmIsNotGuessedAsAnotherCatalogOption() {
        val restored = restoreEcgSettings(legacySavedValues("unknown legacy rhythm"))
        assertNull(restored.scenarioRhythm)
    }

    @Test
    fun typedScenarioSelectionRemainsTypedInSettingsAndLabelProjection() {
        val option = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.RHYTHM, "Асистолия*")!!
        val selected = applyScenarioSelection(EcgSettings(), option)
        assertEquals(option, selected.scenarioRhythm)
        assertEquals("Асистолия*", scenarioSelections(selected).first())
        assertTrue(selected.selectedScenarioOptionId(EcgScenarioGroupId.RHYTHM)?.isDominant == true)
    }
}
""")

build = BUILD.read_text()
if 'versionCode = 369' not in build or 'versionName = "1.1.259"' not in build:
    raise SystemExit("Expected source version 1.1.259/369")
BUILD.write_text(build.replace("versionCode = 369", "versionCode = 370", 1).replace(
    'versionName = "1.1.259"', 'versionName = "1.1.260"', 1
))

# Confirm no remaining raw String field declaration or direct String operations on the migrated rhythm field.
model_text = models.read_text()
if 'val scenarioRhythm: String' in model_text:
    raise SystemExit("scenarioRhythm remains String-typed")
for path in (models, selection, persistence):
    content = path.read_text()
    if 'scenarioRhythm.removeSuffix' in content or 'scenarioRhythm.ifBlank' in content or 'scenarioRhythm.isBlank' in content:
        raise SystemExit(f"Legacy String operation remains in {path.name}")

print("Migrated scenarioRhythm state to EcgScenarioOptionId; kept legacy JSON/saved-state labels at persistence boundaries; version 1.1.260/370.")
