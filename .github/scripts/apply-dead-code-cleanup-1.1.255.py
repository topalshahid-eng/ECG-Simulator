from pathlib import Path

root = Path("source-project/app/src/main/java/com/example/ecgsimulator")

def replace_once(path: str, old: str, new: str) -> None:
    file = root / path
    text = file.read_text()
    if old not in text:
        raise SystemExit(f"Expected source block not found: {path}")
    file.write_text(text.replace(old, new, 1))

replace_once(
    "EcgQrsMeasurement.kt",
    """    val pacingMode = activePacingMode(settings)
    val independentPacing = hasIndependentPacingSelection(settings)
    val dualPacing = isDualPacingScenario(settings)
    val ventricularPacing = settings.rhythm == EcgRhythmKeys.VENTRICULAR_PACING ||
        ((settings.rhythm == EcgRhythmKeys.DUAL_CHAMBER_PACING || independentPacing) && pacingMode in PACING_VENTRICULAR_MODES)
""",
    ""
)

file = root / "EcgQrsMeasurement.kt"
text = file.read_text()
old = """    val variableOffset = when (settings.rhythm) {
        "Мультифокальная предсердная тахикардия" ->
            listOf(-0.022f, 0.018f, 0f)[Math.floorMod(beatNo, 3)]
        "Миграция водителя ритма" ->
            listOf(-0.012f, 0.010f, 0f)[Math.floorMod(beatNo, 3)]
        else -> 0f
    }
    val effectivePr = when (settings.rhythm) {
        EcgRhythmKeys.MOBITZ_I -> wenckebachConduction(beatNo, settings.pr).prMs
        else -> settings.pr
    }
"""
if old not in text:
    raise SystemExit("Expected unused QRS timing block not found")
file.write_text(text.replace(old, "", 1))

file = root / "EcgScenarioControls.kt"
text = file.read_text()
old = """private val AV_BLOCK_RHYTHMS = setOf(
    "AV-блокада I",
    "AV-блокада II — Mobitz I",
    "AV-блокада II — Mobitz II",
    "AV-блокада III"
)

"""
if old not in text:
    raise SystemExit("Expected unused AV_BLOCK_RHYTHMS declaration not found")
file.write_text(text.replace(old, "", 1))

file = root / "EcgStartupRevealSession.kt"
text = file.read_text()
old = """    fun holdScrollOffset(offset: Double) = Unit

    fun effectiveScrollOffset(liveOffset: Double): Double =
        if (liveOffset.isFinite()) liveOffset else 0.0

"""
if old not in text:
    raise SystemExit("Expected reveal no-op methods not found")
file.write_text(text.replace(old, "", 1))

file = root / "EcgTraceCanvas.kt"
text = file.read_text()
old = """        startupRevealSession.holdScrollOffset(liveOffset)
        val offset = startupRevealSession.effectiveScrollOffset(liveOffset)
"""
new = """        val offset = liveOffset.takeIf { it.isFinite() } ?: 0.0
"""
if old not in text:
    raise SystemExit("Expected reveal no-op call sites not found")
file.write_text(text.replace(old, new, 1))

gradle = Path("source-project/app/build.gradle.kts")
text = gradle.read_text()
if 'versionCode = 364' not in text or 'versionName = "1.1.254"' not in text:
    raise SystemExit("Unexpected base version; refusing to bump")
text = text.replace('versionCode = 364', 'versionCode = 365', 1)
text = text.replace('versionName = "1.1.254"', 'versionName = "1.1.255"', 1)
gradle.write_text(text)

removed_symbols = {
    "EcgQrsMeasurement.kt": ("variableOffset", "effectivePr", "dualPacing", "ventricularPacing", "pacingMode", "independentPacing"),
    "EcgScenarioControls.kt": ("AV_BLOCK_RHYTHMS",),
    "EcgStartupRevealSession.kt": ("holdScrollOffset", "effectiveScrollOffset"),
    "EcgTraceCanvas.kt": ("holdScrollOffset", "effectiveScrollOffset"),
}
for filename, names in removed_symbols.items():
    text = (root / filename).read_text()
    for name in names:
        if name in text:
            raise SystemExit(f"Removed symbol {name} still referenced in {filename}")

print("Removed confirmed dead code and reveal no-op wrappers; bumped to 1.1.255/versionCode 365.")
