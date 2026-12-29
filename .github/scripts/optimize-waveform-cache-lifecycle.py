from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
canvas = root / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
tests = root / "app/src/test/java/com/example/ecgsimulator/EcgWaveformCacheTest.kt"
cache_file = root / "app/src/main/java/com/example/ecgsimulator/EcgWaveformCache.kt"

ui = canvas.read_text(encoding="utf-8")
old = """    val waveformCache = remember(settings, lead) {
        EcgWaveformCache(settings, lead, settings.rhythm in VT_RHYTHMS, settings.rhythm == "Фибрилляция предсердий")
    }
    // Reuse the trace geometry between frames. The waveform changes every frame,
    // but allocating a new native-backed Path at display refresh rate is avoidable.
    val waveformPath = remember(settings, lead) { Path() }
"""
new = """    // Gain and paper speed affect drawing geometry, not the synthesized beat profile.
    // Keep the profile cache alive when only these display controls change.
    val waveformSettingsKey = remember(settings) { settings.waveformCacheKey() }
    val waveformCache = remember(waveformSettingsKey, lead) {
        EcgWaveformCache(settings, lead, settings.rhythm in VT_RHYTHMS, settings.rhythm == "Фибрилляция предсердий")
    }
    // The Path is reset before every draw, so it does not need settings as a key.
    // Retain its native allocation across parameter and display-scale changes.
    val waveformPath = remember { Path() }
"""
if old in ui:
    ui = ui.replace(old, new)
elif "val waveformSettingsKey = remember(settings)" not in ui:
    raise SystemExit("EcgCanvas cache remember anchor not found")
canvas.write_text(ui, encoding="utf-8")

cache_source = cache_file.read_text(encoding="utf-8")
if "internal fun EcgSettings.waveformCacheKey()" not in cache_source:
    cache_source += """

// Display gain and paper speed do not affect ecgWave() morphology.
// Excluding them prevents needless profile-cache replacement on display-only changes.
internal fun EcgSettings.waveformCacheKey(): EcgSettings =
    copy(gain = 10f, speed = 25)
"""
    cache_file.write_text(cache_source, encoding="utf-8")

source = tests.read_text(encoding="utf-8")
if "displayOnlyGainAndSpeedChangesKeepWaveformCacheKeyStable" not in source:
    marker = "\n}\n"
    pos = source.rfind(marker)
    if pos < 0: raise SystemExit("Test class end not found")
    test = r"""

    @Test
    fun displayOnlyGainAndSpeedChangesKeepWaveformCacheKeyStable() {
        val base = EcgSettings().normalized()
        assertEquals(base.waveformCacheKey(), base.copy(gain = 5f, speed = 50).waveformCacheKey())
    }

    @Test
    fun waveformParameterChangesRemainPartOfCacheIdentity() {
        val base = EcgSettings().normalized()
        val key = base.waveformCacheKey()
        val waveformChanges = listOf(
            base.copy(heartRate = 90f),
            base.copy(pr = 200f),
            base.copy(qrs = 110f),
            base.copy(qt = 420f),
            base.copy(st = 1f),
            base.copy(axis = 90f),
            base.copy(rhythm = "AV-блокада I"),
            base.copy(finding = "БЛНПГ"),
            base.copy(pacingMode = "VVI"),
            base.copy(pacingRate = 80f),
            base.copy(pacingAvDelay = 180f),
            base.copy(pacingPvarp = 300f),
            base.copy(pacingVrp = 280f),
            base.copy(atrialSensitivity = 2.5f),
            base.copy(ventricularSensitivity = 2.5f),
            base.copy(atrialOutputAmplitude = 4f),
            base.copy(ventricularOutputAmplitude = 4f),
            base.copy(pAmplitudeScale = 1.2f),
            base.copy(qrsWidthScale = 1.2f),
            base.copy(tAmplitudeScale = 1.2f),
            base.copy(completeBlockAtrialRate = 90f),
            base.copy(completeBlockVentricularRate = 45f),
            base.copy(scenarioRhythm = "Синусовый ритм"),
            base.copy(scenarioConduction = "AV-блокада I"),
            base.copy(scenarioAxis = "Отклонение ЭОС влево"),
            base.copy(scenarioMorphology = "БЛНПГ"),
            base.copy(scenarioElectrolyte = "Гиперкалиемия"),
            base.copy(scenarioPacing = "VVI")
        )
        waveformChanges.forEachIndexed { index, changed ->
            assertTrue("Waveform-affecting field change $index was omitted from cache identity",
                key != changed.waveformCacheKey())
        }
    }
"""
    source = source[:pos] + test + source[pos:]
    tests.write_text(source, encoding="utf-8")
print("Separated waveform-cache identity from display-only gain/speed; retained Path allocation; added identity regression tests.")
