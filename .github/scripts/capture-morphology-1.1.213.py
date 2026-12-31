from pathlib import Path
import os

root = Path(os.environ.get("PROJECT_ROOT", ".")).resolve()
test_file = root / "app/src/test/java/com/example/ecgsimulator/EcgRenderedMorphologyTest.kt"
text = test_file.read_text(encoding="utf-8")
marker = "\n}"
assert text.rstrip().endswith("}"), "Expected final class closing brace"
method = """

    @Test fun avDissociationCaptureBeatIsNarrowerThanVentricularEscapeBeat() {
        val capture = EcgSettings(
            scenarioConduction = "AV-диссоциация с захватом (capture beats)",
            completeBlockAtrialRate = 75f,
            completeBlockVentricularRate = 40f,
            pr = 160f,
            qrs = 100f
        )
        val captureBeat = 5
        val escapeBeat = 4
        assertTrue("Selected capture beat must use conducted timing",
            kotlin.math.abs(ventricularQrsPhase(capture, captureBeat)!! - 0.50f) > 0.001f)
        assertTrue("Selected escape beat must retain escape timing",
            kotlin.math.abs(ventricularQrsPhase(capture, escapeBeat)!! - 0.50f) < 0.001f)

        val captureWidth = renderedFwhm(capture, beatNo = captureBeat)
        val escapeWidth = renderedFwhm(capture, beatNo = escapeBeat)
        assertTrue(
            "Capture QRS should be narrower than the ventricular escape QRS: capture=$captureWidth ms, escape=$escapeWidth ms",
            captureWidth + 5f < escapeWidth
        )
    }
"""
trimmed = text.rstrip()\nassert trimmed.endswith("}")\ntest_file.write_text(trimmed[:-1] + method + "\\n}\\n", encoding="utf-8")

gradle = root / "app/build.gradle.kts"
g = gradle.read_text(encoding="utf-8")
assert 'versionCode = 322' in g and 'versionName = "1.1.212"' in g
g = g.replace('versionCode = 322', 'versionCode = 323').replace('versionName = "1.1.212"', 'versionName = "1.1.213"')
gradle.write_text(g, encoding="utf-8")

print("Added rendered capture-vs-escape QRS regression test; bumped to 1.1.213 / 323.")
