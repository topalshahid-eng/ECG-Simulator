from pathlib import Path
import os, re

root = Path(os.environ["PROJECT_ROOT"])
base = root / "app/src/main/java/com/example/ecgsimulator"
adapter = base / "EcgScenarioEngineAdapters.kt"
text = adapter.read_text(encoding="utf-8")

label = "AV-диссоциация с захватом (capture beats)"
old_registry = '"AV-диссоциация"'
if text.count(old_registry) != 3:
    raise SystemExit(f"Expected three AV dissociation registry/predicate anchors, found {text.count(old_registry)}")
text = text.replace(old_registry, old_registry + ', "' + label + '"')
adapter.write_text(text, encoding="utf-8")

timing = base / "EcgRhythmTiming.kt"
t = timing.read_text(encoding="utf-8")
anchor = """internal fun ventricularQrsPhase(settings: EcgSettings, beatNo: Int): Float? {"""
helper = """// A capture beat occurs when an independent atrial impulse reaches the AV
// junction shortly before the scheduled ventricular escape. The escape is
// replaced by a conducted QRS after the configured PR interval.
internal fun avDissociationCaptureQrsPhase(settings: EcgSettings, beatNo: Int): Float? {
    if (settings.effectiveConduction() != "AV-диссоциация с захватом (capture beats)") return null
    val ventricularRate = waveformCycleRate(settings).coerceIn(1f, 300f)
    val rrMs = 60_000f / ventricularRate
    val atrialRate = settings.completeBlockAtrialRate.coerceIn(40f, 180f)
    val pPhase = completeBlockAtrialPhase(beatNo, 0f, atrialRate, ventricularRate)
    val escapePhase = 0.50f
    val timeToEscapeMs = ((escapePhase - pPhase + 1f) % 1f) * rrMs
    val prMs = settings.pr.coerceIn(100f, 220f)
    if (timeToEscapeMs !in 100f..220f) return null
    return (pPhase + prMs / rrMs) % 1f
}

"""
if t.count(anchor) != 1:
    raise SystemExit("ventricularQrsPhase anchor mismatch")
t = t.replace(anchor, helper + anchor, 1)
old = """        pac -> 0.42f
        else -> 0.50f
"""
new = """        pac -> 0.42f
        conduction == "AV-диссоциация с захватом (capture beats)" ->
            avDissociationCaptureQrsPhase(settings, beatNo) ?: 0.50f
        else -> 0.50f
"""
if t.count(old) != 1:
    raise SystemExit("QRS phase return anchor mismatch")
t = t.replace(old, new, 1)
timing.write_text(t, encoding="utf-8")

# Escape complexes are broad; a conducted capture beat is narrow.
adapter_text = adapter.read_text(encoding="utf-8")
old_wide = 'effectiveConduction() in setOf("Неспецифическая внутрижелудочковая задержка", "WPW (синдром Вольфа–Паркинсона–Уайта)", "Блокада ножки + AV-блокада III")'
new_wide = 'effectiveConduction() in setOf("Неспецифическая внутрижелудочковая задержка", "WPW (синдром Вольфа–Паркинсона–Уайта)", "Блокада ножки + AV-блокада III", "' + label + '")'
if adapter_text.count(old_wide) != 1:
    raise SystemExit("wide-conduction registry anchor mismatch")
adapter.write_text(adapter_text.replace(old_wide, new_wide, 1), encoding="utf-8")

waveform = base / "EcgWaveform.kt"
w = waveform.read_text(encoding="utf-8")
old_broad = 'pvc || vt || ventricularEctopicRhythm || s.rhythm == "AVRT (антидромная)" || s.hasWideConductionQrs() ||'
new_broad = 'pvc || vt || ventricularEctopicRhythm || s.rhythm == "AVRT (антидромная)" || (s.hasWideConductionQrs() && avDissociationCaptureQrsPhase(s, beatNo) == null) ||'
if w.count(old_broad) != 1:
    raise SystemExit("broad QRS decision anchor mismatch")
waveform.write_text(w.replace(old_broad, new_broad, 1), encoding="utf-8")

test = root / "app/src/test/java/com/example/ecgsimulator/AvDissociationCaptureBeatTest.kt"
if test.exists():
    raise SystemExit("Capture-beat test already exists")
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class AvDissociationCaptureBeatTest {
    private val captureLabel = "AV-диссоциация с захватом (capture beats)"

    @Test
    fun captureBeatIsScheduledOnlyWhenAnAtrialImpulseCanConductBeforeEscape() {
        val settings = EcgSettings(
            scenarioConduction = captureLabel,
            completeBlockAtrialRate = 75f,
            completeBlockVentricularRate = 40f,
            pr = 160f
        )
        val phases = (0..15).mapNotNull { beat ->
            avDissociationCaptureQrsPhase(settings, beat)
        }
        assertTrue("A drifting atrial clock should occasionally capture the escape rhythm", phases.isNotEmpty())
        assertTrue(phases.all { it in 0f..1f && kotlin.math.abs(it - 0.50f) > 0.001f })
        assertTrue((0..15).any { beat -> ventricularQrsPhase(settings, beat) != 0.50f })
    }

    @Test
    fun ordinaryAvDissociationDoesNotAcquireCaptureBeats() {
        val settings = EcgSettings(
            scenarioConduction = "AV-диссоциация",
            completeBlockAtrialRate = 75f,
            completeBlockVentricularRate = 40f
        )
        assertNull(avDissociationCaptureQrsPhase(settings, 3))
        assertEquals(0.50f, ventricularQrsPhase(settings, 3)!!, 0.0001f)
    }

    @Test
    fun captureVariantIsEnabledAndUsesIndependentAtrialAndVentricularRates() {
        val option = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, captureLabel)!!
        assertTrue(scenarioOptionHasWaveformSupport(option))
        val settings = applyScenarioSelection(EcgSettings(), 1, captureLabel)
        assertEquals(captureLabel, settings.effectiveConduction())
        assertTrue(settings.hasCompleteAvBlock())
        assertEquals(settings.completeBlockVentricularRate, waveformCycleRate(settings), 0f)
    }
}
""", encoding="utf-8")

picker_test = root / "app/src/test/java/com/example/ecgsimulator/ScenarioPickerOptionSpecificEnablementTest.kt"
picker = picker_test.read_text(encoding="utf-8")
unsupported_line = '            "AV-диссоциация с захватом (capture beats)",\n'
if picker.count(unsupported_line) != 1:
    raise SystemExit("Expected exactly one obsolete capture-is-unsupported list entry")
picker = picker.replace(unsupported_line, "", 1)
old_negative_test = '''    @Test
    fun unsupportedCandidateRemainsDisabled() {
        val unsupported = EcgScenarioOptionId.fromLegacy(
            EcgScenarioGroupId.CONDUCTION, "AV-диссоциация с захватом (capture beats)"
        )!!
        assertFalse(scenarioOptionIsEnabled(unsupported, emptyMap()))
    }
'''
if picker.count(old_negative_test) != 1:
    raise SystemExit("Expected exactly one obsolete negative capture test")
picker_test.write_text(picker.replace(old_negative_test, "", 1), encoding="utf-8")

gradle = root / "app/build.gradle.kts"
g = gradle.read_text(encoding="utf-8")
g, n1 = re.subn(r'versionCode\s*=\s*321', 'versionCode = 322', g, count=1)
g, n2 = re.subn(r'versionName\s*=\s*"1\.1\.211"', 'versionName = "1.1.212"', g, count=1)
if n1 != 1 or n2 != 1:
    raise SystemExit("Could not safely bump version to 1.1.212 / 322")
gradle.write_text(g, encoding="utf-8")
print("Added independently timed AV-dissociation capture beats and focused regression tests.")
