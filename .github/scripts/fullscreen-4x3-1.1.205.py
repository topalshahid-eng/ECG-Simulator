from pathlib import Path
import os
root = Path(os.environ.get("PROJECT_ROOT", "."))

def replace_once(path, old, new, label):
    p = root / path
    s = p.read_text()
    count = s.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one match in {path}, found {count}")
    p.write_text(s.replace(old, new, 1))

replace_once("app/src/main/java/com/example/ecgsimulator/MainActivity.kt",
"""package com.example.ecgsimulator
""",
"""package com.example.ecgsimulator

import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
""", "fullscreen imports")

replace_once("app/src/main/java/com/example/ecgsimulator/MainActivity.kt",
"""        tvDisplayController = TvDisplayController(this).also { it.start() }
        setContent { EcgSimulatorApp(tvDisplayController) }
""",
"""        tvDisplayController = TvDisplayController(this).also { it.start() }
        enableImmersiveMode()
        setContent { EcgSimulatorApp(tvDisplayController) }
""", "enable immersive mode on create")

replace_once("app/src/main/java/com/example/ecgsimulator/MainActivity.kt",
"""    override fun onDestroy() {
""",
"""    override fun onWindowFocusChanged(hasFocus: Boolean) {
        super.onWindowFocusChanged(hasFocus)
        if (hasFocus) enableImmersiveMode()
    }

    private fun enableImmersiveMode() {
        WindowCompat.setDecorFitsSystemWindows(window, false)
        WindowInsetsControllerCompat(window, window.decorView).let { controller ->
            controller.hide(WindowInsetsCompat.Type.systemBars())
            controller.systemBarsBehavior =
                WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
        }
    }

    override fun onDestroy() {
""", "immersive mode lifecycle")

replace_once("app/src/main/java/com/example/ecgsimulator/EcgUi.kt",
"""            Column(
                Modifier.fillMaxSize()
                    .windowInsetsPadding(WindowInsets.safeDrawing)
                    .verticalScroll(rememberScrollState())
                    .padding(if (compactLandscape) 2.dp else 5.dp),
""",
"""            Column(
                Modifier.fillMaxSize()
                    .then(
                        if (compactLandscape) Modifier
                        else Modifier.windowInsetsPadding(WindowInsets.safeDrawing)
                            .verticalScroll(rememberScrollState())
                    )
                    .padding(if (compactLandscape) 2.dp else 5.dp),
""", "disable page scrolling in landscape")

replace_once("app/src/main/java/com/example/ecgsimulator/EcgUi.kt",
"""                    Column(
                        Modifier.fillMaxWidth().onGloballyPositioned {
""",
"""                    Column(
                        Modifier.fillMaxWidth()
                            .then(if (compactLandscape) Modifier.weight(1f) else Modifier)
                            .onGloballyPositioned {
""", "expand ECG panel vertically")

replace_once("app/src/main/java/com/example/ecgsimulator/EcgUi.kt",
"""                        LeadGrid(
                            activeLeadSet, settings, running, displayStyle, traceSimulationTimeMs,
                            language, traceSimulationTimeFractionMs, phoneStartupRevealSession,
                            phoneWaveformCaches, onLeadDoubleTap = { expandedLead = it }
                        )
""",
"""                        LeadGrid(
                            activeLeadSet, settings, running, displayStyle, traceSimulationTimeMs,
                            language, traceSimulationTimeFractionMs, phoneStartupRevealSession,
                            phoneWaveformCaches,
                            modifier = if (compactLandscape) Modifier.weight(1f) else Modifier,
                            onLeadDoubleTap = { expandedLead = it }
                        )
""", "give lead grid remaining height")

replace_once("app/src/main/java/com/example/ecgsimulator/EcgUi.kt",
"""                Spacer(Modifier.height(8.dp))
""",
"""                Spacer(Modifier.height(if (compactLandscape) 0.dp else 8.dp))
""", "remove landscape bottom spacer")

replace_once("app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt",
"""internal fun LeadGrid(leads: List<String>, settings: EcgSettings, running: Boolean, style: DisplayStyle, simulationTimeMs: State<Long>, language: String, simulationTimeFractionMs: State<Float>, startupRevealSession: EcgStartupRevealSession, waveformCaches: Map<String, EcgWaveformCache>, onLeadDoubleTap: (String) -> Unit = {}) {
    BoxWithConstraints(Modifier.fillMaxWidth()) {
""",
"""internal fun LeadGrid(leads: List<String>, settings: EcgSettings, running: Boolean, style: DisplayStyle, simulationTimeMs: State<Long>, language: String, simulationTimeFractionMs: State<Float>, startupRevealSession: EcgStartupRevealSession, waveformCaches: Map<String, EcgWaveformCache>, modifier: Modifier = Modifier, onLeadDoubleTap: (String) -> Unit = {}) {
    BoxWithConstraints(modifier.fillMaxWidth()) {
""", "lead grid accepts height constraint")

old = """        Column(
            Modifier.fillMaxWidth().background(Color(0xFF0D1A24), RoundedCornerShape(10.dp)).border(1.dp, Color(0xFF29495C), RoundedCornerShape(10.dp)).padding(if (compactLandscape) 2.dp else 4.dp),
            verticalArrangement = Arrangement.spacedBy(if (compactLandscape) 1.dp else 3.dp)
        ) {
            leadGridRows(leads, columns).forEach { rowLeads ->
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(if (compactLandscape) 2.dp else 5.dp)) {
                    rowLeads.forEach { lead ->
                        Column(Modifier.weight(1f).background(Color(0xFF10202A), RoundedCornerShape(7.dp)).border(1.dp, Color(0xFF244454), RoundedCornerShape(7.dp)).padding(if (compactLandscape) 1.dp else 2.dp).pointerInput(lead) { detectTapGestures(onDoubleTap = { onLeadDoubleTap(lead) }) }) {
                            EcgTrace(
                                Modifier.fillMaxWidth().height(traceHeight), settings, lead, running, style,
"""
new = """        Column(
            (if (compactLandscape) Modifier.fillMaxSize() else Modifier.fillMaxWidth())
                .background(Color(0xFF0D1A24), RoundedCornerShape(10.dp))
                .border(1.dp, Color(0xFF29495C), RoundedCornerShape(10.dp))
                .padding(if (compactLandscape) 2.dp else 4.dp),
            verticalArrangement = Arrangement.spacedBy(if (compactLandscape) 1.dp else 3.dp)
        ) {
            leadGridRows(leads, columns).forEach { rowLeads ->
                Row(
                    Modifier.fillMaxWidth().then(if (compactLandscape) Modifier.weight(1f) else Modifier),
                    horizontalArrangement = Arrangement.spacedBy(if (compactLandscape) 2.dp else 5.dp)
                ) {
                    rowLeads.forEach { lead ->
                        Column(
                            Modifier.weight(1f)
                                .then(if (compactLandscape) Modifier.fillMaxHeight() else Modifier)
                                .background(Color(0xFF10202A), RoundedCornerShape(7.dp))
                                .border(1.dp, Color(0xFF244454), RoundedCornerShape(7.dp))
                                .padding(if (compactLandscape) 1.dp else 2.dp)
                                .pointerInput(lead) { detectTapGestures(onDoubleTap = { onLeadDoubleTap(lead) }) }
                        ) {
                            EcgTrace(
                                (if (compactLandscape) Modifier.fillMaxSize() else Modifier.fillMaxWidth().height(traceHeight)), settings, lead, running, style,
"""
replace_once("app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt", old, new, "make landscape ECG rows fill available height")
replace_once("app/build.gradle.kts", "versionCode = 314", "versionCode = 315", "version code")
replace_once("app/build.gradle.kts", 'versionName = "1.1.204"', 'versionName = "1.1.205"', "version name")
print("Applied fullscreen 4x3 layout; 1.1.205 (315).")
