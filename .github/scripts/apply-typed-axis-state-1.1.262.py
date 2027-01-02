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
replace_once(models, '    val scenarioAxis: String = "",', '    val scenarioAxis: EcgScenarioOptionId? = null,', "typed axis field")
replace_once(
    models,
    '        scenarioConduction = scenarioConduction?.takeIf { it.group == EcgScenarioGroupId.CONDUCTION },',
    '        scenarioConduction = scenarioConduction?.takeIf { it.group == EcgScenarioGroupId.CONDUCTION },\n'
    '        scenarioAxis = scenarioAxis?.takeIf { it.group == EcgScenarioGroupId.AXIS },',
    "typed axis group normalization",
)
replace_once(
    models,
    '    EcgScenarioGroupId.AXIS -> scenarioAxis',
    '    EcgScenarioGroupId.AXIS -> scenarioAxis?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty()',
    "axis legacy projection",
)
replace_once(
    models,
    '        scenarioAxis = stringAt(26, ""), scenarioMorphology = stringAt(27, ""),',
    '        scenarioAxis = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.AXIS, stringAt(26, "")), scenarioMorphology = stringAt(27, ""),',
    "saved-state axis migration",
)
replace_once(
    models,
    '        s.scenarioAxis, s.scenarioMorphology, s.scenarioElectrolyte, s.scenarioPacing',
    '        s.scenarioAxis?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty(), s.scenarioMorphology, s.scenarioElectrolyte, s.scenarioPacing',
    "saved-state axis encoding",
)
replace_once(
    models,
    '    if (group == EcgScenarioGroupId.RHYTHM || group == EcgScenarioGroupId.CONDUCTION) {\n'
    '        val typed = if (group == EcgScenarioGroupId.RHYTHM) scenarioRhythm else scenarioConduction\n'
    '        return typed ?: EcgScenarioOptionId.fromLegacy(group, scenarioSelections(this).getOrNull(group.legacyIndex))\n'
    '    }',
    '    if (group == EcgScenarioGroupId.RHYTHM || group == EcgScenarioGroupId.CONDUCTION || group == EcgScenarioGroupId.AXIS) {\n'
    '        val typed = when (group) {\n'
    '            EcgScenarioGroupId.RHYTHM -> scenarioRhythm\n'
    '            EcgScenarioGroupId.CONDUCTION -> scenarioConduction\n'
    '            else -> scenarioAxis\n'
    '        }\n'
    '        return typed ?: EcgScenarioOptionId.fromLegacy(group, scenarioSelections(this).getOrNull(group.legacyIndex))\n'
    '    }',
    "typed rhythm conduction and axis accessor",
)

selection = BASE / "EcgScenarioSelection.kt"
replace_once(
    selection,
    '    val axisCandidate = settings.scenarioAxis.ifBlank {',
    '    val axisCandidate = (settings.scenarioAxis?.let { it.legacyLabel + if (it.isDominant) "*" else "" } ?: "").ifBlank {',
    "axis selection projection",
)
replace_once(
    selection,
    '        scenarioConduction = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, selected[1]), scenarioAxis = selected[2],',
    '        scenarioConduction = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, selected[1]),\n'
    '        scenarioAxis = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.AXIS, selected[2]),',
    "typed axis selection write",
)

waveform = BASE / "EcgWaveform.kt"
replace_once(
    waveform,
    '    val effectiveAxis = if ((s.scenarioAxis.isBlank() || s.scenarioAxis == "Нормальная ЭОС") && conductionAxis != null) {',
    '    val selectedAxis = s.scenarioAxis?.legacyLabel.orEmpty()\n'
    '    val effectiveAxis = if ((selectedAxis.isBlank() || selectedAxis == "Нормальная ЭОС") && conductionAxis != null) {',
    "waveform typed axis read",
)

persistence = BASE / "EcgScenarioPersistence.kt"
replace_once(
    persistence,
    '                    scenarioAxis = o.optString("scenarioAxis", ""),',
    '                    scenarioAxis = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.AXIS, o.optString("scenarioAxis", "")),',
    "JSON legacy axis migration",
)
replace_once(
    persistence,
    'put("scenarioAxis", s.scenarioAxis);',
    'put("scenarioAxis", s.scenarioAxis?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty());',
    "JSON typed axis serialization",
)

ids = TESTS / "EcgScenarioOptionIdTest.kt"
replace_all(ids, 'scenarioAxis = "Отклонение ЭОС влево",', 'scenarioAxis = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.AXIS, "Отклонение ЭОС влево"),', 2)
replace_all(ids, 'scenarioAxis = "unknown axis"', 'scenarioAxis = null', 1)
replace_all(
    ids,
    '        assertEquals(false, mapped.containsKey(EcgScenarioGroupId.AXIS))',
    '        assertEquals("Нормальная ЭОС", mapped[EcgScenarioGroupId.AXIS]?.legacyLabel)',
    1
)

conflicts = TESTS / "ScenarioConflictMatrixTest.kt"
replace_all(conflicts, 'selected.scenarioAxis)', 'selected.scenarioAxis?.legacyLabel)', 1)

saver = TESTS / "EcgSettingsSaverTest.kt"
replace_all(
    saver,
    'assertEquals("Отклонение ЭОС влево", extended.scenarioAxis)',
    'assertEquals(EcgScenarioOptionId(EcgScenarioGroupId.AXIS, "Отклонение ЭОС влево"), extended.scenarioAxis)',
    1
)

roundtrip = TESTS / "EcgSettingsSaverRoundTripTest.kt"
replace_all(
    roundtrip,
    'scenarioAxis = "Отклонение ЭОС вправо",',
    'scenarioAxis = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.AXIS, "Отклонение ЭОС вправо"),',
    1
)

cache = TESTS / "EcgWaveformCacheIdentityLifecycleTest.kt"
replace_all(
    cache,
    'base.copy(scenarioAxis = "Отклонение ЭОС влево")',
    'base.copy(scenarioAxis = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.AXIS, "Отклонение ЭОС влево"))',
    1
)

new_test = TESTS / "EcgScenarioAxisTypedStateTest.kt"
if new_test.exists():
    raise SystemExit("EcgScenarioAxisTypedStateTest.kt already exists")
new_test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class EcgScenarioAxisTypedStateTest {
    private fun legacySavedValues(axisLabel: String): List<Any?> = listOf(
        72f, 160f, 90f, 380f, 0f, 10f, 25, 60f,
        "Синусовый ритм", "Без дополнительных изменений", "DDD",
        70f, 150f, 250f, 250f, 3f, 3f, 3.5f, 3.5f,
        1f, 1f, 1f, 80f, 40f, "", "", axisLabel
    )

    @Test
    fun legacySavedStateAxisLabelMigratesToTypedIdentity() {
        val restored = restoreEcgSettings(legacySavedValues("Отклонение ЭОС влево"))
        assertEquals(EcgScenarioOptionId(EcgScenarioGroupId.AXIS, "Отклонение ЭОС влево"), restored.scenarioAxis)
    }

    @Test
    fun unknownLegacyAxisIsNotGuessed() {
        assertNull(EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.AXIS, "unknown axis"))
    }

    @Test
    fun typedAxisSelectionRemainsTypedAndProjectsItsLegacyLabel() {
        val option = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.AXIS, "Отклонение ЭОС вправо")!!
        val selected = applyScenarioSelection(EcgSettings(), option)
        assertEquals(option, selected.scenarioAxis)
        assertEquals(option.legacyLabel, scenarioSelections(selected)[2])
        assertEquals(120f, selected.axis, 0f)
    }
}
""")

build = BUILD.read_text()
if 'versionCode = 371' not in build or 'versionName = "1.1.261"' not in build:
    raise SystemExit("Expected source version 1.1.261/371")
BUILD.write_text(build.replace("versionCode = 371", "versionCode = 372", 1).replace(
    'versionName = "1.1.261"', 'versionName = "1.1.262"', 1
))

for path in (models, selection, persistence, waveform):
    content = path.read_text()
    if 'scenarioAxis.isBlank()' in content or 'scenarioAxis.ifBlank' in content:
        raise SystemExit(f"Legacy String operation remains in {path.name}")

print("Migrated scenarioAxis to EcgScenarioOptionId; kept legacy labels at persistence boundaries; version 1.1.262/372.")
