from pathlib import Path
import os
import shutil

root = Path(os.environ["PROJECT_ROOT"])
repository_root = Path(__file__).resolve().parents[2]
for relative_path in (
    "app/src/main/java/com/example/ecgsimulator/EcgStartupRevealSession.kt",
    "app/src/test/java/com/example/ecgsimulator/EcgStartupRevealSessionTest.kt",
):
    source_file = repository_root / relative_path
    destination_file = root / relative_path
    if not source_file.is_file():
        raise SystemExit(f"Required source file is missing from repository: {relative_path}")
    destination_file.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source_file, destination_file)

def replace_once(relative_path: str, old: str, new: str) -> None:
    path = root / relative_path
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected exactly one match in {relative_path}, found {count}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")

canvas = "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
replace_once(canvas,
'''internal fun LeadGrid(leads: List<String>, settings: EcgSettings, running: Boolean, style: DisplayStyle, simulationTimeMs: State<Long>, language: String, simulationTimeFractionMs: State<Float>, onLeadDoubleTap: (String) -> Unit = {}) {
    BoxWithConstraints''',
'''internal fun LeadGrid(leads: List<String>, settings: EcgSettings, running: Boolean, style: DisplayStyle, simulationTimeMs: State<Long>, language: String, simulationTimeFractionMs: State<Float>, onLeadDoubleTap: (String) -> Unit = {}) {
    val startupRevealSession = remember(leads.toSet(), settings.waveformCacheKey()) { EcgStartupRevealSession(leads.toSet()) }
    BoxWithConstraints''')
replace_once(canvas,
'''EcgTrace(Modifier.fillMaxWidth().height(traceHeight), settings, lead, running, style, simulationTimeMs, language, simulationTimeFractionMs)''',
'''EcgTrace(Modifier.fillMaxWidth().height(traceHeight), settings, lead, running, style, simulationTimeMs, language, simulationTimeFractionMs, startupRevealSession)''')
replace_once(canvas,
'''internal fun EcgTrace(modifier: Modifier, settings: EcgSettings, lead: String, running: Boolean, style: DisplayStyle, simulationTimeMs: State<Long>, language: String, simulationTimeFractionMs: State<Float>) {''',
'''internal fun EcgTrace(modifier: Modifier, settings: EcgSettings, lead: String, running: Boolean, style: DisplayStyle, simulationTimeMs: State<Long>, language: String, simulationTimeFractionMs: State<Float>, sharedStartupRevealSession: EcgStartupRevealSession? = null) {''')
replace_once(canvas,
'''    val waveformCache = remember(waveformSettingsKey, lead) {
        EcgWaveformCache(settings, lead, settings.rhythm in VT_RHYTHMS, settings.rhythm == "Фибрилляция предсердий")
    }''',
'''    val startupRevealSession = sharedStartupRevealSession ?: remember(waveformSettingsKey, lead) {
        EcgStartupRevealSession(setOf(lead))
    }
    val waveformCache = remember(waveformSettingsKey, lead, startupRevealSession) {
        EcgWaveformCache(
            settings, lead, settings.rhythm in VT_RHYTHMS, settings.rhythm == "Фибрилляция предсердий",
            onProfileBuilt = { beatNo -> startupRevealSession.profileReady(lead, beatNo) }
        )
    }''')
replace_once(canvas,
'''        waveformCache.prewarm(firstVisibleBeat, 8)''',
'''        val firstPreparedBeat = (firstVisibleBeat - 2).coerceAtLeast(0)
        startupRevealSession.begin(firstPreparedBeat, firstVisibleBeat)
        waveformCache.prewarm(firstPreparedBeat, 32)''')
replace_once(canvas,
'''        val offset = ecgScrollOffset(frameTimeMs, settings.speed, small, frameFractionMs)''',
'''        val liveOffset = ecgScrollOffset(frameTimeMs, settings.speed, small, frameFractionMs)
        startupRevealSession.holdScrollOffset(liveOffset)
        val offset = startupRevealSession.effectiveScrollOffset(liveOffset)''')
replace_once(canvas,
'''        val canvasWidth = size.width.coerceAtLeast(1f)
        val sampleStep''',
'''        val canvasWidth = size.width.coerceAtLeast(1f)
        val sweepSpeedPxPerSecond = small * settings.speed.coerceIn(25, 50).toFloat()
        val revealFrontX = startupRevealSession.revealFrontPx(canvasWidth, sweepSpeedPxPerSecond)
        var leftEdgeReady = false
        var segmentOpen = false
        val sampleStep''')
replace_once(canvas,
'''            val signal = waveformFrameSampler.sample(p, beatNo)
            val yy = baseline - signal * amplitude
            if (sampleIndex == 0) path.moveTo(px, yy) else path.lineTo(px, yy)
        }
        drawPath(path, trace, style = waveformStroke)''',
'''            val beatReady = startupRevealSession.isBeatReady(beatNo)
            // Reveal from the right edge toward the left; keep x/time ordering intact.
            val insideReveal = startupRevealSession.isComplete() || px >= revealFrontX
            if (beatReady && insideReveal) {
                val signal = waveformFrameSampler.sample(p, beatNo)
                val yy = baseline - signal * amplitude
                if (!segmentOpen) path.moveTo(px, yy) else path.lineTo(px, yy)
                segmentOpen = true
                if (sampleIndex == 0) leftEdgeReady = true
            } else {
                segmentOpen = false
                if (sampleIndex == 0) leftEdgeReady = false
            }
        }
        if (!startupRevealSession.isComplete() && revealFrontX <= 0f && leftEdgeReady) {
            startupRevealSession.markLeadViewportReady(lead, liveOffset)
        }
        drawPath(path, trace, style = waveformStroke)''')

replace_once("app/src/main/java/com/example/ecgsimulator/EcgWaveformCache.kt",
'''            prewarmRemaining = beatCount.coerceIn(1, 16)''',
'''            prewarmRemaining = beatCount.coerceIn(1, 64)''')

tv = "app/src/main/java/com/example/ecgsimulator/TvDisplayController.kt"
replace_once(tv,
'''    if (selectedLeads.size == 6) {
        Column(''',
'''    if (selectedLeads.size == 6) {
        val startupRevealSession = remember(selectedLeads.toSet(), content.settings.waveformCacheKey()) { EcgStartupRevealSession(selectedLeads.toSet()) }
        Column(''')
replace_once(tv,
'''                        content.simulationTimeMs, content.language, content.simulationTimeFractionMs
                    )''',
'''                        content.simulationTimeMs, content.language, content.simulationTimeFractionMs, startupRevealSession
                    )''')
replace_once(tv,
'''private fun TvFullScreenLeadGrid(leads: List<String>, content: TvDisplayContent) {
    val background''',
'''private fun TvFullScreenLeadGrid(leads: List<String>, content: TvDisplayContent) {
    val startupRevealSession = remember(leads.toSet(), content.settings.waveformCacheKey()) { EcgStartupRevealSession(leads.toSet()) }
    val background''')
replace_once(tv,
'''                                content.simulationTimeMs,
                                content.language,
                                content.simulationTimeFractionMs
                            )''',
'''                                content.simulationTimeMs,
                                content.language,
                                content.simulationTimeFractionMs,
                                startupRevealSession
                            )''')
print("Applied synchronized progressive startup reveal to phone and TV lead groups.")
