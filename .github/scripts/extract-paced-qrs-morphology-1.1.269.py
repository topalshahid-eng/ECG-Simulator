from pathlib import Path

root = Path("source-project")
waveform = root / "app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt"
source = waveform.read_text(encoding="utf-8")

old = """    val pacedQrsMorphology = if (ventricularPacingWasRequired && ventricularOutputAdequate) {
        // Schematic broad paced QRS with a predominantly negative V1 and broad lateral R.
        when {
            lead == "V1" || lead == "V2" -> gaussian(pacedMorphCenter, 0.035f * pacedWidthScale, -0.78f) + gaussian(pacedMorphCenter + 0.045f * pacedWidthScale, 0.032f * pacedWidthScale, -0.30f)
            lead in LATERAL_LEADS -> gaussian(pacedMorphCenter, 0.040f * pacedWidthScale, 1.05f) + gaussian(pacedMorphCenter + 0.045f * pacedWidthScale, 0.030f * pacedWidthScale, -0.18f)
            else -> gaussian(pacedMorphCenter, 0.038f * pacedWidthScale, 0.65f) + gaussian(pacedMorphCenter + 0.045f * pacedWidthScale, 0.030f * pacedWidthScale, -0.32f)
        }
    } else 0f
"""
new = """    val pacedQrsMorphology = if (ventricularPacingWasRequired && ventricularOutputAdequate) {
        ecgPacedQrsMorphology(lead, p, pacedMorphCenter, pacedWidthScale)
    } else 0f
"""
if old not in source:
    raise SystemExit("Paced QRS morphology extraction anchor missing")
source = source.replace(old, new, 1)
waveform.write_text(source, encoding="utf-8")

helper = root / "app/src/main/java/com/example/ecgsimulator/EcgPacedQrsMorphology.kt"
if helper.exists():
    raise SystemExit("EcgPacedQrsMorphology.kt already exists")
helper.write_text("""package com.example.ecgsimulator

import kotlin.math.exp

// Lead-specific schematic morphology for a captured ventricular-paced complex.
internal fun ecgPacedQrsMorphology(lead: String, sample: Float, center: Float, widthScale: Float): Float {
    fun gaussian(peak: Float, width: Float, amplitude: Float): Float {
        val distance = (sample - peak) / width
        return amplitude * exp(-0.5f * distance * distance)
    }
    return when {
        lead == "V1" || lead == "V2" ->
            gaussian(center, 0.035f * widthScale, -0.78f) +
                gaussian(center + 0.045f * widthScale, 0.032f * widthScale, -0.30f)
        lead in LATERAL_LEADS ->
            gaussian(center, 0.040f * widthScale, 1.05f) +
                gaussian(center + 0.045f * widthScale, 0.030f * widthScale, -0.18f)
        else ->
            gaussian(center, 0.038f * widthScale, 0.65f) +
                gaussian(center + 0.045f * widthScale, 0.030f * widthScale, -0.32f)
    }
}
""", encoding="utf-8")

test = root / "app/src/test/java/com/example/ecgsimulator/EcgPacedQrsMorphologyTest.kt"
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Test

class EcgPacedQrsMorphologyTest {
    @Test
    fun rightPrecordialLeadsHaveNegativeDominantPacedComplex() {
        assertEquals(-0.89161015f, ecgPacedQrsMorphology("V1", 0.5f, 0.5f, 1f), 0.00001f)
        assertEquals(-0.89161015f, ecgPacedQrsMorphology("V2", 0.5f, 0.5f, 1f), 0.00001f)
    }

    @Test
    fun lateralLeadsHaveBroadPositiveDominantPacedComplex() {
        assertEquals(0.99156255f, ecgPacedQrsMorphology("V5", 0.5f, 0.5f, 1f), 0.00001f)
        assertEquals(0.99156255f, ecgPacedQrsMorphology("I", 0.5f, 0.5f, 1f), 0.00001f)
    }

    @Test
    fun otherLeadsRetainIntermediatePacedComplex() {
        assertEquals(0.5461113f, ecgPacedQrsMorphology("II", 0.5f, 0.5f, 1f), 0.00001f)
    }

    @Test
    fun pacedMorphologyFallsAwayOutsideItsQrsPhase() {
        assertEquals(0f, ecgPacedQrsMorphology("V1", 0.9f, 0.5f, 1f), 0.00001f)
    }
}
""", encoding="utf-8")

gradle = root / "app/build.gradle.kts"
gs = gradle.read_text(encoding="utf-8")
if 'versionCode = 378' not in gs or 'versionName = "1.1.268"' not in gs:
    raise SystemExit("Expected 1.1.268 version metadata not found")
gs = gs.replace("versionCode = 378", "versionCode = 379").replace('versionName = "1.1.268"', 'versionName = "1.1.269"')
gradle.write_text(gs, encoding="utf-8")
print("Extracted paced QRS morphology, added 3 focused tests; version 1.1.269.")
