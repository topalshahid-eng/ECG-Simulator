from pathlib import Path
import os

root = Path(os.environ.get("PROJECT_ROOT", ".")).resolve()
test_file = root / "app/src/test/java/com/example/ecgsimulator/VentricularParasystoleTest.kt"
source = test_file.read_text(encoding="utf-8").rstrip()
assert source.endswith("}"), "Expected final class closing brace"
method = """

    @Test fun fusionActivationChangesTheRenderedQrsAgainstSinusOnlyControl() {
        val settings = applyScenarioSelection(EcgSettings(), 0, "Парасистолия желудочковая")
        val rr = 60_000f / settings.heartRate
        val beat = (0..40).first {
            ventricularParasystoleTiming(it, rr, 0.50f)?.fusion == true
        }
        val timing = ventricularParasystoleTiming(beat, rr, 0.50f)!!
        val fusionPhase = timing.qrsPhase!!
        val context = EcgBeatContext(settings, "II", false, false, beat)
        assertTrue("Selected beat must be classified as fusion", context.ventricularParasystoleFusion)

        val control = settings.copy(rhythm = "Синусовый ритм")
        val differences = (-100..100 step 5).map { offsetMs ->
            val phase = fusionPhase + offsetMs / rr
            val fused = ecgWave(phase, settings, "II", vt = false, af = false, beatNo = beat)
            val sinus = ecgWave(phase, control, "II", vt = false, af = false, beatNo = beat)
            kotlin.math.abs(fused - sinus)
        }
        assertTrue(
            "Fusion must produce a measurable rendered QRS contribution; max delta=${differences.maxOrNull()}",
            differences.maxOrNull()!! > 0.08f
        )
    }
"""
test_file.write_text(source[:-1] + method + "\n}\n", encoding="utf-8")

gradle = root / "app/build.gradle.kts"
g = gradle.read_text(encoding="utf-8")
assert 'versionCode = 323' in g and 'versionName = "1.1.213"' in g
g = g.replace('versionCode = 323', 'versionCode = 324').replace('versionName = "1.1.213"', 'versionName = "1.1.214"')
gradle.write_text(g, encoding="utf-8")
print("Added rendered ventricular parasystolic fusion regression; bumped to 1.1.214 / 324.")
