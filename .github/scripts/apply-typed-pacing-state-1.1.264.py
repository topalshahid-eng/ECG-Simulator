from pathlib import Path
import re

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
typed_state = BASE / "EcgScenarioTypedState.kt"
model_source = models.read_text()
start_marker = "// Rhythm selection is now a typed identity; the remaining five dimensions"
end_marker = "internal fun safeSavedFloat"
start = model_source.index(start_marker)
end = model_source.index(end_marker, start)
if typed_state.exists():
    raise SystemExit("EcgScenarioTypedState.kt already exists")
typed_block = model_source[start:end]
typed_block = typed_block.replace(
    "// Rhythm selection is now a typed identity; the remaining five dimensions\\n"
    "// are migrated independently to avoid a risky all-at-once state rewrite.",
    "// All six scenario dimensions are stored as typed identities. Legacy labels\\n"
    "// are projected only at persistence and presentation boundaries."
)
typed_state.write_text("package com.example.ecgsimulator" + chr(10) * 2 + typed_block)
models.write_text(model_source[:start] + model_source[end:])
replace_once(models, '    val scenarioPacing: String = ""', '    val scenarioPacing: EcgScenarioOptionId? = null', "typed pacing field")
replace_once(
    models,
    '        scenarioElectrolyte = scenarioElectrolyte?.takeIf { it.group == EcgScenarioGroupId.ELECTROLYTE },',
    '        scenarioElectrolyte = scenarioElectrolyte?.takeIf { it.group == EcgScenarioGroupId.ELECTROLYTE },\n'
    '        scenarioPacing = scenarioPacing?.takeIf { it.group == EcgScenarioGroupId.PACING },',
    "typed pacing group normalization",
)
replace_once(
    typed_state,
    '    EcgScenarioGroupId.PACING -> scenarioPacing',
    '    EcgScenarioGroupId.PACING -> scenarioPacing?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty()',
    "pacing legacy projection",
)
replace_once(
    models,
    '        scenarioPacing = stringAt(29, "")',
    '        scenarioPacing = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.PACING, stringAt(29, ""))',
    "saved-state pacing migration",
)
replace_once(
    models,
    '        s.scenarioElectrolyte?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty(), s.scenarioPacing',
    '        s.scenarioElectrolyte?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty(),\n'
    '        s.scenarioPacing?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty()',
    "saved-state pacing encoding",
)
replace_once(
    typed_state,
    '        group == EcgScenarioGroupId.AXIS || group == EcgScenarioGroupId.MORPHOLOGY ||\n'
    '        group == EcgScenarioGroupId.ELECTROLYTE\n'
    '    ) {',
    '        group == EcgScenarioGroupId.AXIS || group == EcgScenarioGroupId.MORPHOLOGY ||\n'
    '        group == EcgScenarioGroupId.ELECTROLYTE || group == EcgScenarioGroupId.PACING\n'
    '    ) {',
    "typed first six scenario group accessor guard",
)
replace_once(
    typed_state,
    '            EcgScenarioGroupId.MORPHOLOGY -> scenarioMorphology\n'
    '            else -> scenarioElectrolyte',
    '            EcgScenarioGroupId.MORPHOLOGY -> scenarioMorphology\n'
    '            EcgScenarioGroupId.ELECTROLYTE -> scenarioElectrolyte\n'
    '            else -> scenarioPacing',
    "typed first six scenario group accessor branch",
)
replace_once(
    models,
    'internal fun hasIndependentPacingSelection(settings: EcgSettings): Boolean {\n'
    '    if (canonicalPacingMode(settings.scenarioPacing) == null && canonicalPacingFaultMode(settings.scenarioPacing) == null && settings.scenarioPacing !in setOf(',
    'internal fun hasIndependentPacingSelection(settings: EcgSettings): Boolean {\n'
    '    val pacingSelection = settings.scenarioPacing?.legacyLabel.orEmpty()\n'
    '    if (canonicalPacingMode(pacingSelection) == null && canonicalPacingFaultMode(pacingSelection) == null && pacingSelection !in setOf(',
    "independent pacing typed read",
)
replace_once(
    models,
    'internal fun activePacingMode(settings: EcgSettings): String = when {\n'
    '    settings.isPacemakerSyndromeScenario() || settings.isLeadFractureScenario() || settings.isInsulationFailureScenario() || settings.isBatteryDepletionScenario() || settings.isElectromagneticInterferenceScenario() || settings.scenarioPacing in setOf("Стимуляция с inappropriate inhibition", "Стимуляция с inappropriate triggering", "Стимуляция с синтезом (fusion)") -> "VVI"\n'
    '    else -> canonicalPacingMode(settings.scenarioPacing) ?: settings.pacingMode\n'
    '}',
    'internal fun activePacingMode(settings: EcgSettings): String {\n'
    '    val pacingSelection = settings.scenarioPacing?.legacyLabel.orEmpty()\n'
    '    return when {\n'
    '        settings.isPacemakerSyndromeScenario() || settings.isLeadFractureScenario() || settings.isInsulationFailureScenario() || settings.isBatteryDepletionScenario() || settings.isElectromagneticInterferenceScenario() || pacingSelection in setOf("Стимуляция с inappropriate inhibition", "Стимуляция с inappropriate triggering", "Стимуляция с синтезом (fusion)") -> "VVI"\n'
    '        else -> canonicalPacingMode(pacingSelection) ?: settings.pacingMode\n'
    '    }\n'
    '}',
    "active pacing mode typed read",
)

selection = BASE / "EcgScenarioSelection.kt"
replace_once(
    selection,
    '    val pacingCandidate = settings.scenarioPacing.ifBlank {',
    '    val pacingCandidate = (settings.scenarioPacing?.let { it.legacyLabel + if (it.isDominant) "*" else "" } ?: "").ifBlank {',
    "pacing selection projection",
)
replace_once(
    selection,
    '        scenarioElectrolyte = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.ELECTROLYTE, selected[4]),\n'
    '        scenarioPacing = selected[5]',
    '        scenarioElectrolyte = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.ELECTROLYTE, selected[4]),\n'
    '        scenarioPacing = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.PACING, selected[5])',
    "typed pacing selection write",
)

persistence = BASE / "EcgScenarioPersistence.kt"
replace_once(
    persistence,
    '                    scenarioPacing = o.optString("scenarioPacing", ""),',
    '                    scenarioPacing = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.PACING, o.optString("scenarioPacing", "")),',
    "JSON legacy pacing migration",
)
replace_once(
    persistence,
    'put("scenarioPacing", s.scenarioPacing)',
    'put("scenarioPacing", s.scenarioPacing?.let { it.legacyLabel + if (it.isDominant) "*" else "" }.orEmpty())',
    "JSON typed pacing serialization",
)

# Engine consumers use the typed option's canonical catalogue label.
for filename in ("EcgParameterEditorCard.kt", "EcgPacingUi.kt"):
    path = BASE / filename
    content = path.read_text()
    old = 'mode.takeIf { settings.scenarioPacing in PACING_MODES } ?: settings.scenarioPacing' if filename == "EcgParameterEditorCard.kt" else 'it.takeIf { settings.scenarioPacing in PACING_MODES } ?: settings.scenarioPacing'
    arg = "mode" if filename == "EcgParameterEditorCard.kt" else "it"
    new = f'if (canonicalPacingMode(settings.scenarioPacing?.legacyLabel.orEmpty()) != null) EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.PACING, {arg}) else settings.scenarioPacing'
    replace_once(path, old, new, f"{filename} typed mode update")

pacing_ui = BASE / "EcgPacingUi.kt"
replace_all(
    pacing_ui,
    'canonicalPacingFaultMode(settings.scenarioPacing)',
    'canonicalPacingFaultMode(settings.scenarioPacing?.legacyLabel.orEmpty())',
    2
)

canvas = BASE / "EcgTraceCanvas.kt"
replace_once(
    canvas,
    'canonicalPacingFaultMode(settings.scenarioPacing)',
    'canonicalPacingFaultMode(settings.scenarioPacing?.legacyLabel.orEmpty())',
    "Canvas pacing fault read",
)

waveform = BASE / "EcgWaveform.kt"
source = waveform.read_text()
anchor = '    val independentPacing = context.independentPacing\n'
if source.count(anchor) != 1:
    raise SystemExit("Expected unique independent pacing anchor in EcgWaveform.kt")
source = source.replace(anchor, anchor + '    val scenarioPacing = s.scenarioPacing?.legacyLabel.orEmpty()\n', 1)
source = source.replace('canonicalPacingFaultMode(s.scenarioPacing)', 'canonicalPacingFaultMode(scenarioPacing)')
source = source.replace('s.scenarioPacing == "', 'scenarioPacing == "')
if 's.scenarioPacing ==' in source or 'canonicalPacingFaultMode(s.scenarioPacing)' in source:
    raise SystemExit("Raw String pacing comparison remains in EcgWaveform.kt")
waveform.write_text(source)

timing = BASE / "EcgRhythmTiming.kt"
source = timing.read_text()
source = source.replace('scenarioPacing == "', 'scenarioPacing?.legacyLabel == "')
source = source.replace('canonicalPacingFaultMode(settings.scenarioPacing)', 'canonicalPacingFaultMode(settings.scenarioPacing?.legacyLabel.orEmpty())')
source = source.replace('settings.scenarioPacing == "', 'settings.scenarioPacing?.legacyLabel == "')
timing.write_text(source)

# Convert test fixtures and assertions to typed IDs. Empty or non-pacing labels
# represent no independent pacing selection and therefore become null.
test_files = list(TESTS.glob("*.kt"))
for path in test_files:
    source = path.read_text()
    if "scenarioPacing" not in source:
        continue
    source = re.sub(
        r'scenarioPacing = "([^"]*)"',
        lambda m: 'scenarioPacing = null' if not m.group(1) or m.group(1) == "Синусовый ритм"
        else 'scenarioPacing = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.PACING, "' + m.group(1) + '")',
        source
    )
    source = re.sub(
        r'scenarioPacing = (label|alias|canonical)([,\n)])',
        r'scenarioPacing = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.PACING, \1)\2',
        source
    )
    path.write_text(source)

saver_test = TESTS / "EcgSettingsSaverTest.kt"
replace_once(
    saver_test,
    'assertEquals("Без стимуляции", extended.scenarioPacing)',
    'assertEquals(EcgScenarioOptionId(EcgScenarioGroupId.PACING, "Без стимуляции"), extended.scenarioPacing)',
    "typed pacing saved-state assertion",
)
replace_once(
    saver_test,
    'assertEquals("", legacy.scenarioPacing)',
    'assertEquals(null, legacy.scenarioPacing)',
    "empty legacy pacing saved-state assertion",
)

new_test = TESTS / "EcgScenarioPacingTypedStateTest.kt"
if new_test.exists():
    raise SystemExit("EcgScenarioPacingTypedStateTest.kt already exists")
new_test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class EcgScenarioPacingTypedStateTest {
    private fun legacySavedValues(pacingLabel: String): List<Any?> = listOf(
        72f, 160f, 90f, 380f, 0f, 10f, 25, 60f,
        "Синусовый ритм", "Без дополнительных изменений", "DDD",
        70f, 150f, 250f, 250f, 3f, 3f, 3.5f, 3.5f,
        1f, 1f, 1f, 80f, 40f, "", "", "", "", "", pacingLabel
    )

    @Test
    fun legacySavedStatePacingModeMigratesToTypedIdentity() {
        val restored = restoreEcgSettings(legacySavedValues("VVI"))
        assertEquals(
            EcgScenarioOptionId(EcgScenarioGroupId.PACING, "Желудочковая стимуляция (VVI)"),
            restored.scenarioPacing
        )
    }

    @Test
    fun unknownLegacyPacingLabelIsNotGuessed() {
        assertNull(EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.PACING, "unknown pacing mode"))
        assertNull(EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.PACING, "Синусовый ритм"))
    }

    @Test
    fun typedPacingFaultSelectionRemainsTypedAndActivatesItsModel() {
        val option = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.PACING, "Стимуляция с pacemaker syndrome")!!
        val selected = applyScenarioSelection(EcgSettings(), option)
        assertEquals(option, selected.scenarioPacing)
        assertTrue(selected.isPacemakerSyndromeScenario())
        assertEquals("VVI", activePacingMode(selected))
        assertEquals(option.legacyLabel, scenarioSelections(selected)[5])
    }
}
""")

build = BUILD.read_text()
if 'versionCode = 373' not in build or 'versionName = "1.1.263"' not in build:
    raise SystemExit("Expected source version 1.1.263/373")
BUILD.write_text(build.replace("versionCode = 373", "versionCode = 374", 1).replace(
    'versionName = "1.1.263"', 'versionName = "1.1.264"', 1
))

for path in (models, selection, persistence, waveform, timing, pacing_ui, canvas):
    content = path.read_text()
    if 'scenarioPacing.isBlank()' in content or 'scenarioPacing.ifBlank' in content or 'scenarioPacing in PACING_MODES' in content:
        raise SystemExit(f"Legacy String operation remains in {path.name}")

print("Migrated scenarioPacing to EcgScenarioOptionId across settings, waveform, pacing UI, timing and persistence; version 1.1.264/374.")
