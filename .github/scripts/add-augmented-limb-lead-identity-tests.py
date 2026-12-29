from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
test = root / "app/src/test/java/com/example/ecgsimulator/EcgLeadProjectionMatrixTest.kt"
source = test.read_text(encoding="utf-8")
marker = """    @Test
    fun frontalPlaneProjectionChangesPolarityConsistentlyWithAxis() {"""
addition = """    @Test
    fun augmentedLimbLeadsMatchNormalizedEinthovenIdentitiesAcrossFullAxisSweep() {
        // aVR/aVL/aVF are normalized to unit lead vectors in this educational
        // projection model, so their identities include the 1/sqrt(3) factor.
        val normalization = kotlin.math.sqrt(3f)
        for (axis in -180..180) {
            val degrees = axis.toFloat()
            val leadI = leadScale("I", degrees)
            val leadII = leadScale("II", degrees)
            assertEquals("aVR identity at axis=$axis", -(leadI + leadII) / normalization,
                leadScale("aVR", degrees), 0.0002f)
            assertEquals("aVL identity at axis=$axis", (2f * leadI - leadII) / normalization,
                leadScale("aVL", degrees), 0.0002f)
            assertEquals("aVF identity at axis=$axis", (2f * leadII - leadI) / normalization,
                leadScale("aVF", degrees), 0.0002f)
        }
    }

"""
if "augmentedLimbLeadsMatchNormalizedEinthovenIdentitiesAcrossFullAxisSweep" not in source:
    if marker not in source:
        raise SystemExit("Projection test insertion point not found")
    source = source.replace(marker, addition + marker, 1)
test.write_text(source, encoding="utf-8")
print("Added full 361-degree sweep for normalized aVR/aVL/aVF limb-lead identities.")
