from pathlib import Path
import os
import re

root = Path(os.environ["PROJECT_ROOT"])
canvas = root / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
source = canvas.read_text(encoding="utf-8")

pattern = re.compile(
    r'(?P<indent>\s*)// aVL may be nearly isoelectric with a normal \+60-degree axis\. Retain\n'
    r'(?P=indent)// a small signed deflection instead of collapsing its entire QRS to zero\.\n'
    r'(?P=indent)if \(lead == "aVL" && kotlin\.math\.abs\(projection\) < 0\.25f\) \{\n'
    r'(?P=indent)    if \(projection < -0\.01f\) -0\.25f else 0\.25f\n'
    r'(?P=indent)\} else projection'
)
source, count = pattern.subn(
    lambda m: m.group("indent") + "// Preserve the true geometric projection, including an isoelectric aVL at +60 degrees.\n"
              + m.group("indent") + "projection",
    source,
    count=1
)
if count != 1:
    if "Preserve the true geometric projection, including an isoelectric aVL at +60 degrees." not in source:
        raise SystemExit("Expected aVL projection clamp was not found; no source changes made")

test = root / "app/src/test/java/com/example/ecgsimulator/EcgLeadProjectionMatrixTest.kt"
t = test.read_text(encoding="utf-8")
t = t.replace(
    'val axes = listOf(-180f, -150f, -90f, -30f, 0f, 45f, 90f, 150f, 180f)',
    'val axes = listOf(-180f, -150f, -90f, -30f, 0f, 45f, 60f, 90f, 150f, 180f)'
)
t = t.replace(
    'assertTrue("aVL should retain a small positive near-isoelectric signal", leadScale("aVL", 60f) >= 0.25f)',
    'assertTrue("aVL should be isoelectric at a +60-degree axis", kotlin.math.abs(leadScale("aVL", 60f)) < 0.001f)'
)
t = t.replace(
    'fun normalAvlWaveformRemainsSmallAndPositiveAtItsNearIsoelectricAxis() {',
    'fun normalAvlWaveformRemainsNearIsoelectricAtItsExpectedAxis() {'
)
t = t.replace(
    'assertTrue("aVL should not become a dominant inverted complex in this normal-axis preset", qrsAtPeak > 0.05f)\n        assertTrue("aVL should remain smaller than lead II", qrsAtPeak < ecgWave(0.50f, settings, "II", vt = false, af = false, beatNo = 0))',
    'val leadII = ecgWave(0.50f, settings, "II", vt = false, af = false, beatNo = 0)\n        assertTrue("aVL should remain small near its isoelectric axis", kotlin.math.abs(qrsAtPeak) < kotlin.math.abs(leadII) * 0.20f)'
)
test.write_text(t, encoding="utf-8")

legacy_test = root / "app/src/test/java/com/example/ecgsimulator/CalibrationAndAvlTest.kt"
legacy_source = legacy_test.read_text(encoding="utf-8")
old_test = """    @Test
    fun normalAxisKeepsAvlQrsSmallAndPositiveInsteadOfFlatOrInverted() {
        val settings = EcgSettings(axis = 60f, rhythm = "Синусовый ритм", finding = "Без дополнительных изменений")
        val scale = leadScale("aVL", settings.axis)
        val signalAtRPeak = ecgWave(0.50f, settings, "aVL", vt = false, af = false, beatNo = 0)
        assertTrue("aVL projection should retain a small positive QRS", scale >= 0.25f)
        assertTrue("Normal aVL R peak should be positive", signalAtRPeak > 0.05f)
    }"""
new_test = """    @Test
    fun normalAxisKeepsAvlNearIsoelectricAtSixtyDegrees() {
        val settings = EcgSettings(axis = 60f, rhythm = "Синусовый ритм", finding = "Без дополнительных изменений")
        val scale = leadScale("aVL", settings.axis)
        val signalAtRPeak = ecgWave(0.50f, settings, "aVL", vt = false, af = false, beatNo = 0)
        val leadIIRPeak = ecgWave(0.50f, settings, "II", vt = false, af = false, beatNo = 0)
        assertTrue("aVL projection should be near zero at a +60-degree axis", kotlin.math.abs(scale) < 0.001f)
        assertTrue("Normal aVL QRS should remain small near its isoelectric axis", kotlin.math.abs(signalAtRPeak) < kotlin.math.abs(leadIIRPeak) * 0.20f)
    }"""
if old_test in legacy_source:
    legacy_source = legacy_source.replace(old_test, new_test, 1)
elif "fun normalAxisKeepsAvlNearIsoelectricAtSixtyDegrees()" not in legacy_source:
    raise SystemExit("Expected legacy aVL assertion was not found; no legacy test changes made")
legacy_test.write_text(legacy_source, encoding="utf-8")
canvas.write_text(source, encoding="utf-8")
print("Removed the non-physiologic aVL projection floor; extended Einthoven checks to +60 degrees and corrected the aVL regression expectations.")
