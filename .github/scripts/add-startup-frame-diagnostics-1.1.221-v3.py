from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()
base=root/"app/src/main/java/com/example/ecgsimulator"
p=base/"StartupFrameDiagnostics.kt"
s=p.read_text()
s=s.replace("internal class StartupFrameDiagnostics(activity: Activity, private val onReport: (String) -> Unit) {","internal class StartupFrameDiagnostics(activity: Activity, private val started: Long, private val onReport: (String) -> Unit) {")
s=s.replace("    private val started = System.nanoTime()\n","")
s=s.replace("    private val lock = Any()\n","    private val lock = Any()\n    private val stageEvents = ArrayList<Pair<String, Long>>()\n    fun markStage(name: String) { synchronized(lock) { if (!stopped && stageEvents.none { it.first == name }) stageEvents.add(name to System.nanoTime()) } }\n",1)
s=s.replace("    private var missingIntendedVsyncCount = 0\n","    private var missingIntendedVsyncCount = 0\n    private var preEpochFrames = 0\n")
s=s.replace("                    bucket = (frameElapsedNs / 2_000_000_000L).toInt().coerceIn(0, 5)","                    if (frameElapsedNs < 0L) preEpochFrames++\n                    bucket = if (frameElapsedNs < 0L) (elapsed / 2_000.0).toInt().coerceIn(0, 5) else (frameElapsedNs / 2_000_000_000L).toInt().coerceIn(0, 5)")
s=s.replace("val frameElapsedMs = if (intendedVsyncNs > 0L) (intendedVsyncNs - started) / 1_000_000.0 else elapsed","val frameElapsedMs = if (intendedVsyncNs > started) (intendedVsyncNs - started) / 1_000_000.0 else elapsed")
s=s.replace('                appendLine("Кадров без intended VSYNC: " + missingIntendedVsyncCount)','                appendLine("Кадров без intended VSYNC: " + missingIntendedVsyncCount)\n                appendLine("Кадров до эпохи замера (учтены по времени callback): " + preEpochFrames)\n                appendLine("Этапы запуска (мс от входа в onCreate):")\n                stageEvents.forEach { (name, time) -> appendLine(name + ": " + String.format(Locale.US, "%.1f мс", (time - started) / 1_000_000.0)) }')
s=s.replace("    fun start() {\n        window.addOnFrameMetricsAvailableListener(listener, callback)","    fun start() {\n        markStage(\"FrameMetrics: до регистрации listener\")\n        window.addOnFrameMetricsAvailableListener(listener, callback)\n        markStage(\"FrameMetrics: listener зарегистрирован\")")
p.write_text(s)

p=base/"MainActivity.kt"; s=p.read_text()
s=s.replace("import android.os.Bundle\n","import android.os.Bundle\n",1)
s=s.replace("    private var startupFrameDiagnostics: StartupFrameDiagnostics? = null\n","    private var startupFrameDiagnostics: StartupFrameDiagnostics? = null\n    private var startupDiagnosticEpochNs: Long = 0L\n",1)
s=s.replace("    override fun onCreate(savedInstanceState: Bundle?) {\n        super.onCreate(savedInstanceState)","    override fun onCreate(savedInstanceState: Bundle?) {\n        startupDiagnosticEpochNs = System.nanoTime()\n        super.onCreate(savedInstanceState)",1)
old='''        tvDisplayController = TvDisplayController(this).also { it.start() }
        enableImmersiveMode()
        startupFrameDiagnostics = StartupFrameDiagnostics(this) { report ->
            startupDiagnosticReport.value = report
        }.also { it.start() }
        setContent { EcgSimulatorApp(tvDisplayController, startupDiagnosticReport.value) }'''
new='''        val diagnostics = StartupFrameDiagnostics(this, startupDiagnosticEpochNs) { report -> startupDiagnosticReport.value = report }
        startupFrameDiagnostics = diagnostics
        diagnostics.markStage("Activity.onCreate: после super")
        tvDisplayController = TvDisplayController(this).also { it.start() }
        diagnostics.markStage("TvDisplayController.start завершён")
        enableImmersiveMode()
        diagnostics.markStage("Immersive mode настроен")
        diagnostics.start()
        diagnostics.markStage("Перед setContent")
        setContent { EcgSimulatorApp(tvDisplayController, startupDiagnosticReport.value) { stage -> diagnostics.markStage(stage) } }
        diagnostics.markStage("setContent вернулся")'''
assert old in s, "Activity block not found"
s=s.replace(old,new,1); p.write_text(s)

p=base/"EcgUi.kt"; s=p.read_text()
if "import androidx.compose.ui.draw.drawWithContent" not in s:
    s=s.replace("import androidx.compose.ui.draw.drawWithCache\n","import androidx.compose.ui.draw.drawWithCache\nimport androidx.compose.ui.draw.drawWithContent\n",1)
s=s.replace("internal fun EcgSimulatorApp(tvDisplayController: TvDisplayController, startupDiagnosticReport: String? = null) {","internal fun EcgSimulatorApp(tvDisplayController: TvDisplayController, startupDiagnosticReport: String? = null, startupStage: (String) -> Unit = {}) {",1)
needle="    val context = LocalContext.current\n"
assert needle in s
s=s.replace(needle,needle+'    SideEffect { startupStage("Compose: первая композиция завершена") }\n',1)
old='    Surface(Modifier.fillMaxSize(), color = Color(0xFF08131D)) {'
new='    Surface(Modifier.fillMaxSize().onGloballyPositioned { startupStage("Compose: первый layout завершён") }.drawWithContent { drawContent(); startupStage("Compose: первый draw завершён") }, color = Color(0xFF08131D)) {'
assert old in s
s=s.replace(old,new,1); p.write_text(s)

p=root/"app/build.gradle.kts"; s=p.read_text()
s=s.replace("versionCode = 1332","versionCode = 1333",1).replace('versionName = "1.1.221-frame-diagnostic-2"','versionName = "1.1.221-frame-diagnostic-3"',1)
p.write_text(s)
print("v3 milestones and epoch correction applied")
