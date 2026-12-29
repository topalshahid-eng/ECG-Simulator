from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
target = root / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
source = target.read_text(encoding="utf-8")
old = """    if (leadAngle != null) {
        val radians = (axisDegrees - leadAngle) * PI.toFloat() / 180f
        val projection = kotlin.math.cos(radians).coerceIn(-1f, 1f)
        // aVL may be nearly isoelectric with a normal +60-degree axis. Retain
        // a small signed deflection instead of collapsing its entire QRS to zero.
        if (lead == "aVL" && kotlin.math.abs(projection) < 0.25f) {
            if (projection < -0.01f) -0.25f else 0.25f
        } else projection
    }
    return when (lead) {
"""
new = """    return if (leadAngle != null) {
        val radians = (axisDegrees - leadAngle) * PI.toFloat() / 180f
        val projection = kotlin.math.cos(radians).coerceIn(-1f, 1f)
        // aVL may be nearly isoelectric with a normal +60-degree axis. Retain
        // a small signed deflection instead of collapsing its entire QRS to zero.
        if (lead == "aVL" && kotlin.math.abs(projection) < 0.25f) {
            if (projection < -0.01f) -0.25f else 0.25f
        } else projection
    } else {
        when (lead) {
"""
if old not in source:
    raise SystemExit("Expected leadScale implementation not found; refusing a broad or unsafe edit")
source = source.replace(old, new, 1)
# Close the fallback when expression before the function's existing closing brace.
old_tail = """    else -> 1f
    }
}

internal fun pLeadScale"""
new_tail = """    else -> 1f
        }
    }
}

internal fun pLeadScale"""
if old_tail not in source:
    raise SystemExit("Expected leadScale fallback terminator not found; refusing to continue")
source = source.replace(old_tail, new_tail, 1)
target.write_text(source, encoding="utf-8")
print("Fixed frontal-plane leadScale: limb-lead cosine projection is now returned; chest-lead presets remain unchanged")
