import os
from pathlib import Path

root = Path(os.environ["PROJECT_ROOT"])
engine = root / "app/src/main/java/com/example/ecgsimulator/EcgEngine.kt"
test = root / "app/src/test/java/com/example/ecgsimulator/VentricularQrsAudioGateTest.kt"

s = engine.read_text()
old = """    if (qrsPhase == null || currentCycle == lastBeepCycle) return false
    if (!currentPhase.isFinite() || !qrsPhase.isFinite()) return false
    return currentPhase >= qrsPhase.toDouble()"""
new = """    // Simulation time can be reset or restored; never beep for an older cycle.
    if (qrsPhase == null || currentCycle <= lastBeepCycle) return false
    if (!currentPhase.isFinite() || !qrsPhase.isFinite()) return false
    if (currentPhase !in 0.0..1.0 || qrsPhase !in 0f..1f) return false
    return currentPhase >= qrsPhase.toDouble()"""
if old not in s:
    raise SystemExit("Audio gate implementation not found")
s = s.replace(old, new, 1)
engine.write_text(s)

t = test.read_text()
insert = """
    @Test fun restoredOrResetSimulationTimeDoesNotTriggerOldCycleBeep() {
        assertFalse(shouldEmitVentricularQrsBeep(20L, 19L, 0.90, 0.50f))
        assertFalse(shouldEmitVentricularQrsBeep(20L, 20L, 0.90, 0.50f))
    }

    @Test fun invalidNormalizedPhasesAreRejected() {
        assertFalse(shouldEmitVentricularQrsBeep(10L, 11L, -0.01, 0.50f))
        assertFalse(shouldEmitVentricularQrsBeep(10L, 11L, 1.01, 0.50f))
        assertFalse(shouldEmitVentricularQrsBeep(10L, 11L, 0.80, -0.01f))
        assertFalse(shouldEmitVentricularQrsBeep(10L, 11L, 0.80, 1.01f))
    }
"""
if "restoredOrResetSimulationTimeDoesNotTriggerOldCycleBeep" not in t:
    pos = t.rfind("\n}")
    t = t[:pos] + insert + t[pos:]
test.write_text(t)
print("Hardened audio gate against backward/reset simulation time and invalid phase values.")
