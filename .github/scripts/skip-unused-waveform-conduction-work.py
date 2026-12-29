from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
path = root / "app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt"
source = path.read_text(encoding="utf-8")

old = """    val wenckebach = wenckebachConduction(beatNo, s.pr)
    val mobitzI = s.rhythm == EcgRhythmKeys.MOBITZ_I && !wenckebach.conducted
    val mobitzIIConduction = mobitzIiConduction(beatNo, s.pr)
    val mobitzII = s.rhythm == EcgRhythmKeys.MOBITZ_II && !mobitzIIConduction.conducted
"""
new = """    // These beat-level conduction records are needed only for their matching
    // AV-block rhythm. Avoid constructing them for every sample in the other
    // 11-lead traces during cold-cache fallback and profile generation.
    val wenckebach = if (s.rhythm == EcgRhythmKeys.MOBITZ_I) {
        wenckebachConduction(beatNo, s.pr)
    } else null
    val mobitzI = wenckebach?.conducted == false
    val mobitzIIConduction = if (s.rhythm == EcgRhythmKeys.MOBITZ_II) {
        mobitzIiConduction(beatNo, s.pr)
    } else null
    val mobitzII = mobitzIIConduction?.conducted == false
"""
if source.count(old) != 1:
    raise SystemExit("Expected conduction hot-path block exactly once")
source = source.replace(old, new)

old = """        EcgRhythmKeys.MOBITZ_I -> wenckebach.prMs
        EcgRhythmKeys.MOBITZ_II -> mobitzIIConduction.prMs
"""
new = """        EcgRhythmKeys.MOBITZ_I -> wenckebach?.prMs ?: s.pr
        EcgRhythmKeys.MOBITZ_II -> mobitzIIConduction?.prMs ?: s.pr
"""
if source.count(old) != 1:
    raise SystemExit("Expected effective PR block exactly once")
source = source.replace(old, new)

old = """    val completeBlockAtrialPhase = completeBlockAtrialPhase(
        beatNo = beatNo,
        samplePhase = p,
        atrialRate = completeBlockAtrialRate,
        ventricularRate = effectiveRate
    )
"""
new = """    // The independent atrial phase is relevant only in complete AV block.
    // Do not perform double-precision phase arithmetic for every normal beat.
    val completeBlockAtrialPhase = if (completeBlock) {
        completeBlockAtrialPhase(
            beatNo = beatNo,
            samplePhase = p,
            atrialRate = completeBlockAtrialRate,
            ventricularRate = effectiveRate
        )
    } else 0f
"""
if source.count(old) != 1:
    raise SystemExit("Expected complete-block phase block exactly once")
source = source.replace(old, new)

path.write_text(source, encoding="utf-8")
print("Applied conditional beat-level conduction and complete-block phase calculations.")
