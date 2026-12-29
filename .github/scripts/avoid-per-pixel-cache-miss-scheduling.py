from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
path = root / "app/src/main/java/com/example/ecgsimulator/EcgWaveformCache.kt"
source = path.read_text()

old = """                currentBeatNo = beatNo
                currentProfile = findProfile(beatNo)
                profileResolved = true
            }
            val profile = currentProfile
            return if (profile == null) {
                scheduleProfile(beatNo)
                ecgWave(safePhase, settings, lead, ventricularTachycardia, atrialFibrillation, beatNo)
"""
new = """                currentBeatNo = beatNo
                currentProfile = findProfile(beatNo)
                profileResolved = true
                // A missing profile is requested once when this beat is first
                // encountered in the frame, not once for every horizontal pixel.
                if (currentProfile == null) scheduleProfile(beatNo)
            }
            val profile = currentProfile
            return if (profile == null) {
                ecgWave(safePhase, settings, lead, ventricularTachycardia, atrialFibrillation, beatNo)
"""
if old not in source:
    if "if (currentProfile == null) scheduleProfile(beatNo)" in source:
        print("FrameSampler miss scheduling already optimized; no changes needed.")
    else:
        raise SystemExit("Expected FrameSampler sampling block not found; refusing unsafe patch.")
else:
    path.write_text(source.replace(old, new, 1))
    print("Moved cache-miss scheduling to once-per-beat-per-frame resolution.")
