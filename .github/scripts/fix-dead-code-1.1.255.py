from pathlib import Path

ROOT = Path("source-project")
BASE = ROOT / "app/src/main/java/com/example/ecgsimulator"
BUILD = ROOT / "app/build.gradle.kts"


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    source = path.read_text()
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one exact match, found {count}")
    path.write_text(source.replace(old, new, 1))


qrs = BASE / "EcgQrsMeasurement.kt"
replace_once(
    qrs,
    "    val pacingMode = activePacingMode(settings)\n    val independentPacing = hasIndependentPacingSelection(settings)\n",
    "",
    "unused pacing locals",
)
replace_once(
    qrs,
    "    val variableOffset = when (settings.rhythm) {\n"
    '        "Мультифокальная предсердная тахикардия" ->\n'
    "            listOf(-0.022f, 0.018f, 0f)[Math.floorMod(beatNo, 3)]\n"
    '        "Миграция водителя ритма" ->\n'
    "            listOf(-0.012f, 0.010f, 0f)[Math.floorMod(beatNo, 3)]\n"
    "        else -> 0f\n"
    "    }\n"
    "    val effectivePr = when (settings.rhythm) {\n"
    "        EcgRhythmKeys.MOBITZ_I -> wenckebachConduction(beatNo, settings.pr).prMs\n"
    "        else -> settings.pr\n"
    "    }\n",
    "",
    "unused QRS timing locals",
)
controls = BASE / "EcgScenarioControls.kt"
replace_once(
    controls,
    'private val AV_BLOCK_RHYTHMS = setOf(\n'
    '    "AV-блокада I",\n'
    '    "AV-блокада II — Mobitz I",\n'
    '    "AV-блокада II — Mobitz II",\n'
    '    "AV-блокада III"\n'
    ")\n\n",
    "",
    "unused AV block set",
)
reveal = BASE / "EcgStartupRevealSession.kt"
replace_once(
    reveal,
    "    fun holdScrollOffset(offset: Double) = Unit\n\n"
    "    fun effectiveScrollOffset(liveOffset: Double): Double =\n"
    "        if (liveOffset.isFinite()) liveOffset else 0.0\n\n",
    "",
    "no-op reveal scroll methods",
)
canvas = BASE / "EcgTraceCanvas.kt"
replace_once(
    canvas,
    "        startupRevealSession.holdScrollOffset(liveOffset)\n"
    "        val offset = startupRevealSession.effectiveScrollOffset(liveOffset)\n",
    "        val offset = liveOffset.takeIf { it.isFinite() } ?: 0.0\n",
    "reveal scroll call site",
)

build = BUILD.read_text()
if 'versionName = "1.1.254"' not in build or "versionCode = 364" not in build:
    raise SystemExit("Unexpected source version; expected 1.1.254/364")
BUILD.write_text(build.replace("versionCode = 364", "versionCode = 365").replace(
    'versionName = "1.1.254"', 'versionName = "1.1.255"'
))

checks = {
    qrs: ["variableOffset", "effectivePr", "ventricularPacing", "dualPacing", "pacingMode", "independentPacing"],
    controls: ["AV_BLOCK_RHYTHMS"],
    reveal: ["holdScrollOffset", "effectiveScrollOffset"],
    canvas: ["holdScrollOffset", "effectiveScrollOffset"],
}
for path, identifiers in checks.items():
    source = path.read_text()
    for identifier in identifiers:
        if identifier in source:
            raise SystemExit(f"Unexpected remaining {identifier} in {path}")

print("Removed confirmed dead declarations and no-op reveal wrappers; version 1.1.255 (365).")
