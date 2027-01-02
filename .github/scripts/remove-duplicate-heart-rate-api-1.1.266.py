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

# The settings-aware overload is the only production API. The older three-
# argument helper is used only by tests and duplicates a subset of its logic.
timing = BASE / "EcgRhythmTiming.kt"
source = timing.read_text()
start = source.index("internal fun displayedHeartRate(\n    heartRate: Float,")
end = source.index("\ninternal data class WenckebachConduction", start)
timing.write_text(source[:start] + source[end+1:])

render_test = TESTS / "EcgRenderedMorphologyTest.kt"
source = render_test.read_text()
old_call = "displayedHeartRate(settings.heartRate, settings.rhythm, settings.completeBlockVentricularRate)"
if source.count(old_call) != 2:
    raise SystemExit("Expected two legacy displayedHeartRate calls in rendered morphology tests")
render_test.write_text(source.replace(old_call, "displayedHeartRate(settings)"))

heart_test = TESTS / "DisplayedHeartRateTest.kt"
heart_test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Test

class DisplayedHeartRateTest {
    @Test
    fun completeAvBlockUsesIndependentVentricularRate() {
        val settings = EcgSettings(
            heartRate = 90f,
            rhythm = EcgRhythmKeys.AV_BLOCK_III,
            completeBlockVentricularRate = 42f
        )
        assertEquals(42f, displayedHeartRate(settings), 0f)
    }

    @Test
    fun otherRhythmsContinueToUseConfiguredHeartRate() {
        val settings = EcgSettings(heartRate = 90f, rhythm = EcgRhythmKeys.SINUS)
        assertEquals(90f, displayedHeartRate(settings), 0f)
    }

    @Test
    fun selectedRateIsSanitizedAndBounded() {
        assertEquals(
            72f,
            displayedHeartRate(EcgSettings(rhythm = EcgRhythmKeys.AV_BLOCK_III, completeBlockVentricularRate = Float.NaN)),
            0f
        )
        assertEquals(240f, displayedHeartRate(EcgSettings(heartRate = 500f)), 0f)
        assertEquals(0f, displayedHeartRate(EcgSettings(heartRate = -5f)), 0f)
    }

    @Test
    fun completeBlockUsesOneRateForMonitorAndWaveformTiming() {
        val settings = EcgSettings(
            heartRate = 95f,
            rhythm = EcgRhythmKeys.AV_BLOCK_III,
            completeBlockVentricularRate = 36f
        )
        val monitorRate = displayedHeartRate(settings)
        val waveformRate = waveformCycleRate(settings)
        assertEquals(36f, monitorRate, 0f)
        assertEquals(monitorRate, waveformRate, 0f)
    }

    @Test
    fun nonFiniteGeneralHeartRateUsesSafeFallback() {
        assertEquals(72f, displayedHeartRate(EcgSettings(heartRate = Float.POSITIVE_INFINITY)), 0f)
    }

    @Test
    fun nonOrganizedDominantRhythmsDoNotDisplayAnOrganizedHeartRate() {
        listOf(
            EcgRhythmKeys.ASYSTOLE_WITH_P_WAVES,
            EcgRhythmKeys.VENTRICULAR_FIBRILLATION,
            EcgRhythmKeys.VENTRICULAR_FLUTTER
        ).forEach { rhythm ->
            assertEquals(0f, displayedHeartRate(EcgSettings(heartRate = 72f, rhythm = rhythm)), 0f)
        }
    }
}
""")

build = BUILD.read_text()
if 'versionCode = 375' not in build or 'versionName = "1.1.265"' not in build:
    raise SystemExit("Expected source version 1.1.265/375")
BUILD.write_text(build.replace("versionCode = 375", "versionCode = 376", 1).replace(
    'versionName = "1.1.265"', 'versionName = "1.1.266"', 1
))

print("Removed unused three-argument displayedHeartRate overload; migrated tests to the single settings-aware production API; version 1.1.266/376.")
