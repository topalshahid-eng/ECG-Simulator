from pathlib import Path
import os

root = Path(os.environ.get("PROJECT_ROOT", "."))
test_file = root / "app/src/test/java/com/example/ecgsimulator/VentricularParasystoleTest.kt"
source = test_file.read_text(encoding="utf-8")
marker = "\n}\n"
assert source.endswith(marker), "Unexpected test file ending"
test = r"""

    @Test fun fusionBeatIsFiniteAndLeadProjectedAcrossAllStandardLeads() {
        val settings = applyScenarioSelection(EcgSettings(), 0, "Парасистолия желудочковая")
        val rr = 60_000f / settings.heartRate
        val beat = (0..40).first {
            ventricularParasystoleTiming(it, rr, 0.50f)?.fusion == true
        }
        val phase = ventricularParasystoleTiming(beat, rr, 0.50f)!!.qrsPhase!!
        val control = settings.copy(rhythm = "Синусовый ритм")
        val leads = standardLeads
        val leadDeltas = leads.map { lead ->
            val samples = (-100..100 step 5).map { offset ->
                val samplePhase = phase + offset / rr
                val fused = ecgWave(samplePhase, settings, lead, false, false, beat)
                val sinus = ecgWave(samplePhase, control, lead, false, false, beat)
                assertTrue("Non-finite fusion sample in $lead", fused.isFinite())
                assertTrue("Non-finite sinus control sample in $lead", sinus.isFinite())
                kotlin.math.abs(fused - sinus)
            }
            samples.maxOrNull() ?: 0f
        }
        val materiallyChangedLeads = leadDeltas.count { it > 0.01f }
        assertTrue(
            "Fusion should project into the standard 12-lead display; changed=$materiallyChangedLeads, deltas=$leadDeltas",
            materiallyChangedLeads >= 10
        )
        assertTrue("Lead-specific projections should not all be identical",
            (leadDeltas.maxOrNull() ?: 0f) - (leadDeltas.minOrNull() ?: 0f) > 0.01f)
    }
"""
test_file.write_text(source[:-len(marker)] + test + marker, encoding="utf-8")

gradle = root / "app/build.gradle.kts"
build = gradle.read_text(encoding="utf-8")
assert 'versionCode = 325' in build and 'versionName = "1.1.215"' in build
build = build.replace('versionCode = 325', 'versionCode = 326').replace('versionName = "1.1.215"', 'versionName = "1.1.216"')
gradle.write_text(build, encoding="utf-8")

notes = root / "RELEASE_NOTES_1.1.216.md"
notes.write_text("""# ECG Simulator 1.1.216

- Added a rendered regression audit for ventricular parasystolic fusion beats across all 12 standard ECG leads.
- Verifies finite samples, measurable fusion contribution, and lead-dependent projection.
- No waveform algorithm or UI behavior changed in this release.
- Based on the device-confirmed 1.1.215 source baseline.
""", encoding="utf-8")
