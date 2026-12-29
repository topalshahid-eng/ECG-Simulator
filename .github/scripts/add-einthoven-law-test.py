from pathlib import Path

root = Path(__import__("os").environ["PROJECT_ROOT"])
target = root / "app/src/test/java/com/example/ecgsimulator/EcgLeadProjectionMatrixTest.kt"
text = target.read_text(encoding="utf-8")
marker = "    @Test\n    fun frontalPlaneProjectionChangesPolarityConsistentlyWithAxis()"
test = """    @Test
    fun einthovenLawRemainsConsistentAcrossFrontalAxes() {
        // In the simplified frontal-plane vector model, lead II equals I + III.
        // Avoids no special axis assumptions and exercises positive/negative projections.
        val axes = listOf(-180f, -150f, -90f, -30f, 0f, 45f, 90f, 150f, 180f)
        axes.forEach { axis ->
            val leadI = leadScale("I", axis)
            val leadII = leadScale("II", axis)
            val leadIII = leadScale("III", axis)
            assertEquals("Einthoven II = I + III at axis=$axis", leadI + leadIII, leadII, 0.0002f)
        }
    }

"""
if "einthovenLawRemainsConsistentAcrossFrontalAxes" not in text:
    if marker not in text:
        raise SystemExit("Insertion marker not found in EcgLeadProjectionMatrixTest.kt")
    target.write_text(text.replace(marker, test + marker, 1), encoding="utf-8")
    print("Added Einthoven-law multi-axis regression test.")
else:
    print("Einthoven-law regression test already present.")
