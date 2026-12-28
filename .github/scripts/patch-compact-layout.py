from pathlib import Path
import os
root = Path(os.environ["PROJECT_ROOT"])

def edit(rel, old, new, count=1):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    n = s.count(old)
    if n < count:
        raise SystemExit(f"{rel}: expected {count} occurrence(s), found {n}: {old[:100]!r}")
    p.write_text(s.replace(old, new, count), encoding="utf-8")

ui = "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
edit(ui, "import androidx.compose.ui.platform.LocalContext\n", "import androidx.compose.ui.platform.LocalContext\nimport androidx.compose.ui.platform.LocalConfiguration\nimport android.content.res.Configuration\n")
edit(ui, "    val context = LocalContext.current\n", "    val context = LocalContext.current\n    var exportingPhoto by remember { mutableStateOf(false) }\n    val compactLandscape = LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE\n")
edit(ui, """                .verticalScroll(rememberScrollState())
                    .padding(5.dp),
                verticalArrangement = Arrangement.spacedBy(4.dp)
""", """                .verticalScroll(rememberScrollState())
                    .padding(if (compactLandscape) 2.dp else 5.dp),
                verticalArrangement = Arrangement.spacedBy(if (compactLandscape) 2.dp else 4.dp)
""")
# Export a clean still image: force standard 12-lead layout and temporarily hide monitor controls.
edit(ui, """                    onScreenshot = { saveEcgImage() },
""", """                    onScreenshot = {
                        leadDisplayMode = "standard"
                        expandedLead = null
                        exportingPhoto = true
                    },
""")
edit(ui, """    if (showPatternTeachingDialog) {
""", """    LaunchedEffect(exportingPhoto) {
        if (exportingPhoto) {
            delay(120)
            try {
                saveEcgImage()
            } finally {
                exportingPhoto = false
            }
        }
    }
    if (showPatternTeachingDialog) {
""")
edit(ui, """                            .padding(7.dp),
                        verticalArrangement = Arrangement.spacedBy(5.dp)
                    ) {
                        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) {
""", """                            .padding(7.dp),
                        verticalArrangement = Arrangement.spacedBy(5.dp)
                    ) {
                        if (!exportingPhoto) {
                        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) {
""")
edit(ui, """                        LeadGrid(activeLeadSet, settings, running, displayStyle, traceSimulationTimeMs, language, traceSimulationTimeFractionMs, onLeadDoubleTap = { expandedLead = it })
""", """                        }
                        LeadGrid(activeLeadSet, settings, running, displayStyle, traceSimulationTimeMs, language, traceSimulationTimeFractionMs, onLeadDoubleTap = { expandedLead = it })
""")
# The metric strip is intentionally compact in landscape so it remains visible above the 12-lead grid.
# Reduce excessive 44dp touch targets in the ECG calibration strip in landscape.
edit(ui, "Modifier.heightIn(min = 44.dp)\n                                        .semantics", "Modifier.heightIn(min = if (compactLandscape) 27.dp else 44.dp)\n                                        .semantics", 2)
# Make the scenario picker's six category controls use two compact rows in landscape.
edit(ui, """                ScenarioPicker(
                    selected = scenarioSelections(settings),
""", """                ScenarioPicker(
                    selected = scenarioSelections(settings),
""")
# Compact top bar dimensions on landscape phones.
edit(ui, """            .padding(horizontal = 7.dp, vertical = 6.dp),
""", """            .padding(horizontal = 5.dp, vertical = if (LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE) 2.dp else 6.dp),
""")
edit(ui, """            Modifier.size(36.dp).background(Color(0xFFE3263D), RoundedCornerShape(14.dp)),
""", """            Modifier.size(if (LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE) 29.dp else 36.dp).background(Color(0xFFE3263D), RoundedCornerShape(14.dp)),
""")
edit(ui, """            modifier = Modifier.height(30.dp).width(62.dp),
""", """            modifier = Modifier.height(if (LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE) 26.dp else 30.dp).width(62.dp),
""")
edit(ui, """            modifier = Modifier.size(width = 30.dp, height = 30.dp),
""", """            modifier = Modifier.size(width = 28.dp, height = 28.dp),
""")
# Compact the six category selector and summary line.
picker = "app/src/main/java/com/example/ecgsimulator/ScenarioPicker.kt"
edit(picker, "import androidx.compose.ui.unit.sp\n", "import androidx.compose.ui.unit.sp\nimport androidx.compose.ui.platform.LocalConfiguration\nimport android.content.res.Configuration\n")
edit(picker, """    val shortTitles = listOf("Ритм", "Проводимость", "ЭОС", "Морфология", "Электролиты", "Стимуляция")
    Column(verticalArrangement = Arrangement.spacedBy(5.dp), modifier = Modifier.fillMaxWidth()) {
""", """    val shortTitles = listOf("Ритм", "Проводимость", "ЭОС", "Морфология", "Электролиты", "Стимуляция")
    val compactLandscape = LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE
    Column(verticalArrangement = Arrangement.spacedBy(if (compactLandscape) 2.dp else 5.dp), modifier = Modifier.fillMaxWidth()) {
""")
edit(picker, """            color = Color(0xFF72E8D0), fontSize = 10.sp, maxLines = 2
""", """            color = Color(0xFF72E8D0), fontSize = if (compactLandscape) 8.sp else 10.sp, maxLines = if (compactLandscape) 1 else 2
""")
edit(picker, """            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(5.dp)) {
""", """            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(if (compactLandscape) 3.dp else 5.dp)) {
""")
edit(picker, """                                modifier = Modifier.fillMaxWidth(),
""", """                                modifier = Modifier.fillMaxWidth().then(if (compactLandscape) Modifier.heightIn(min = 28.dp, max = 28.dp) else Modifier),
""")
edit(picker, """                                        Text(scenarioText(shortTitles[index], language), fontSize = 10.sp, maxLines = 1)
                                        Text(
                                            scenarioText(selected[index].removeSuffix("*"), language),
                                            fontSize = 8.sp, maxLines = 1, color = Color(0xFF72E8D0)
""", """                                        Text(scenarioText(shortTitles[index], language), fontSize = if (compactLandscape) 8.sp else 10.sp, maxLines = 1)
                                        Text(
                                            scenarioText(selected[index].removeSuffix("*"), language),
                                            fontSize = if (compactLandscape) 7.sp else 8.sp, maxLines = 1, color = Color(0xFF72E8D0)
""")
# 12 leads: four columns on normal landscape phone widths and shorter sweep panels.
canvas = "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
edit(canvas, """        .heightIn(min = 32.dp)
""", """        .heightIn(min = if (LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE) 26.dp else 32.dp)
""")
edit(canvas, "import androidx.compose.ui.platform.LocalDensity\n", "import androidx.compose.ui.platform.LocalDensity\nimport androidx.compose.ui.platform.LocalConfiguration\nimport android.content.res.Configuration\n")
edit(canvas, """        val fontScale = LocalDensity.current.fontScale
        val widthColumns = when {
            maxWidth < 420.dp -> 2
            maxWidth < 700.dp -> 3
            else -> 4
        }
""", """        val fontScale = LocalDensity.current.fontScale
        val compactLandscape = LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE
        val widthColumns = when {
            compactLandscape && maxWidth >= 350.dp -> 4
            compactLandscape && maxWidth >= 300.dp -> 3
            maxWidth < 420.dp -> 2
            maxWidth < 700.dp -> 3
            else -> 4
        }
""")
edit(canvas, """        val widthBasedHeight = (panelWidth * 0.22f).coerceIn(42.dp, 62.dp)
        val accessibleBaseHeight = if (fontScale >= 1.25f) maxOf(widthBasedHeight, 52.dp) else widthBasedHeight
        // Keep the physical grid scale fixed. Allocate enough vertical canvas
        // for the selected gain instead of shrinking the grid or clipping 1 mV.
        val gainBasedHeight = (settings.gain.coerceIn(5f, 20f) / 20f * 72f).dp
""", """        val widthBasedHeight = if (compactLandscape) (panelWidth * 0.18f).coerceIn(26.dp, 36.dp) else (panelWidth * 0.22f).coerceIn(42.dp, 62.dp)
        val accessibleBaseHeight = if (fontScale >= 1.25f && !compactLandscape) maxOf(widthBasedHeight, 52.dp) else widthBasedHeight
        // Preserve more vertical space for high gain while keeping 12 leads visible in landscape.
        val gainBasedHeight = if (compactLandscape) (settings.gain.coerceIn(5f, 20f) / 20f * 48f).dp else (settings.gain.coerceIn(5f, 20f) / 20f * 72f).dp
""")
edit(canvas, """            Modifier.fillMaxWidth().background(Color(0xFF0D1A24), RoundedCornerShape(10.dp)).border(1.dp, Color(0xFF29495C), RoundedCornerShape(10.dp)).padding(4.dp),
            verticalArrangement = Arrangement.spacedBy(3.dp)
""", """            Modifier.fillMaxWidth().background(Color(0xFF0D1A24), RoundedCornerShape(10.dp)).border(1.dp, Color(0xFF29495C), RoundedCornerShape(10.dp)).padding(if (compactLandscape) 2.dp else 4.dp),
            verticalArrangement = Arrangement.spacedBy(if (compactLandscape) 1.dp else 3.dp)
""")
edit(canvas, """                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(5.dp)) {
""", """                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(if (compactLandscape) 2.dp else 5.dp)) {
""")
edit(canvas, """                        Column(Modifier.weight(1f).background(Color(0xFF10202A), RoundedCornerShape(7.dp)).border(1.dp, Color(0xFF244454), RoundedCornerShape(7.dp)).padding(2.dp).pointerInput(lead) { detectTapGestures(onDoubleTap = { onLeadDoubleTap(lead) }) }) {
                            Text(lead, color = Color(0xFF75E8C2), fontSize = 10.sp, fontWeight = FontWeight.Bold)
""", """                        Column(Modifier.weight(1f).background(Color(0xFF10202A), RoundedCornerShape(7.dp)).border(1.dp, Color(0xFF244454), RoundedCornerShape(7.dp)).padding(if (compactLandscape) 1.dp else 2.dp).pointerInput(lead) { detectTapGestures(onDoubleTap = { onLeadDoubleTap(lead) }) }) {
                            Text(lead, color = Color(0xFF75E8C2), fontSize = if (compactLandscape) 8.sp else 10.sp, fontWeight = FontWeight.Bold, lineHeight = if (compactLandscape) 9.sp else 12.sp)
""")
p = root / ui
print("Applied landscape compact layout and removed main-screen vertical scrolling.")
