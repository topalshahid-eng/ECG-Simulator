from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
base = root / "app/src/main/java/com/example/ecgsimulator"
p = base / "StartupFrameDiagnostics.kt"
s = p.read_text(encoding="utf-8")

# Trace markers and a lightweight Choreographer observer. It records only counters;
# no per-frame disk I/O, logging, allocations, or UI updates occur in the callback.
s = s.replace("import android.os.Handler\n", "import android.os.Handler\nimport android.os.Trace\nimport android.view.Choreographer\n", 1)
s = s.replace(
    "    private val lock = Any()\n",
    """    private val lock = Any()
    private var frameCallbackCount = 0
    private var frameCallbackIntervalCount = 0
    private var frameCallbackIntervalTotalNs = 0L
    private var frameCallbackIntervalMaxNs = 0L
    private var frameCallbackIntervalsOver16Ms = 0
    private var frameCallbackWorkTotalNs = 0L
    private var frameCallbackWorkMaxNs = 0L
    private var frameCallbackLatenessTotalNs = 0L
    private var frameCallbackLatenessMaxNs = 0L
    private var previousFrameTimeNs = 0L
    private val frameCallback = object : Choreographer.FrameCallback {
        override fun doFrame(frameTimeNanos: Long) {
            val callbackStartNs = System.nanoTime()
            Trace.beginSection("ECG.Choreographer.doFrame")
            synchronized(lock) {
                if (!stopped) {
                    frameCallbackCount++
                    if (previousFrameTimeNs > 0L && frameTimeNanos > previousFrameTimeNs) {
                        val interval = frameTimeNanos - previousFrameTimeNs
                        frameCallbackIntervalCount++
                        frameCallbackIntervalTotalNs += interval
                        if (interval > frameCallbackIntervalMaxNs) frameCallbackIntervalMaxNs = interval
                        if (interval > 16_666_667L) frameCallbackIntervalsOver16Ms++
                    }
                    val lateness = (callbackStartNs - frameTimeNanos).coerceAtLeast(0L)
                    frameCallbackLatenessTotalNs += lateness
                    if (lateness > frameCallbackLatenessMaxNs) frameCallbackLatenessMaxNs = lateness
                    previousFrameTimeNs = frameTimeNanos
                }
            }
            Trace.endSection()
            val workNs = System.nanoTime() - callbackStartNs
            synchronized(lock) {
                if (!stopped) {
                    frameCallbackWorkTotalNs += workNs
                    if (workNs > frameCallbackWorkMaxNs) frameCallbackWorkMaxNs = workNs
                    Choreographer.getInstance().postFrameCallback(this)
                }
            }
        }
    }
""",
    1
)
s = s.replace(
    '    fun markStage(name: String) { synchronized(lock) { if (!stopped && stageEvents.none { it.first == name }) stageEvents.add(name to System.nanoTime()) } }',
    """    fun markStage(name: String) {
        val traceId = when (name) {
            "Compose: первая композиция завершена" -> 1
            "Compose: первый layout завершён" -> 2
            "Compose: первый draw завершён" -> 3
            else -> 0
        }
        if (traceId != 0 && android.os.Build.VERSION.SDK_INT >= 29) {
            val traceName = when (traceId) {
                1 -> "ECG.Compose.FirstComposition"
                2 -> "ECG.Compose.FirstLayout"
                else -> "ECG.Compose.FirstDraw"
            }
            Trace.endAsyncSection(traceName, traceId)
        }
        synchronized(lock) {
            if (!stopped && stageEvents.none { it.first == name }) stageEvents.add(name to System.nanoTime())
        }
    }""",
    1
)
s = s.replace(
    "    fun start() {\n        markStage(\"FrameMetrics: до регистрации listener\")",
    """    fun start() {
        Choreographer.getInstance().postFrameCallback(frameCallback)
        markStage("FrameMetrics: до регистрации listener")""",
    1
)
s = s.replace(
    "        window.removeOnFrameMetricsAvailableListener(listener)\n        worker.quitSafely()",
    "        window.removeOnFrameMetricsAvailableListener(listener)\n        Choreographer.getInstance().removeFrameCallback(frameCallback)\n        worker.quitSafely()",
    1
)
# cancel() and finish() both need to stop the observer; replace all remaining matching cleanup sites.
s = s.replace(
    "        window.removeOnFrameMetricsAvailableListener(listener)\n        worker.quitSafely()",
    "        window.removeOnFrameMetricsAvailableListener(listener)\n        Choreographer.getInstance().removeFrameCallback(frameCallback)\n        worker.quitSafely()",
    1
)
# Add concise callback metrics to the final report.
s = s.replace(
    '                appendLine("Кадров без intended VSYNC: " + missingIntendedVsyncCount)',
    """                appendLine("Кадров без intended VSYNC: " + missingIntendedVsyncCount)
                appendLine("Choreographer callbacks: " + frameCallbackCount)
                appendLine("Интервал frameTimeNanos: среднее=" + (if (frameCallbackIntervalCount > 0) ms(frameCallbackIntervalTotalNs / frameCallbackIntervalCount) else "нет данных") + " мс, max=" + ms(frameCallbackIntervalMaxNs) + " мс, интервалов >16,7 мс=" + frameCallbackIntervalsOver16Ms)
                appendLine("Опоздание callback относительно frameTimeNanos: среднее=" + (if (frameCallbackCount > 0) ms(frameCallbackLatenessTotalNs / frameCallbackCount) else "нет данных") + " мс, max=" + ms(frameCallbackLatenessMaxNs) + " мс")
                appendLine("Время работы нашего Choreographer callback: среднее=" + (if (frameCallbackCount > 0) ms(frameCallbackWorkTotalNs / frameCallbackCount) else "нет данных") + " мс, max=" + ms(frameCallbackWorkMaxNs))""",
    1
)
p.write_text(s, encoding="utf-8")

# Instrument Activity synchronous work and async Compose milestones in the trace.
main = base / "MainActivity.kt"
s = main.read_text(encoding="utf-8")
if "import android.os.Trace" not in s:
    s = s.replace("import android.os.Bundle\n", "import android.os.Bundle\nimport android.os.Trace\n", 1)
s = s.replace(
    "        startupDiagnosticEpochNs = System.nanoTime()\n        super.onCreate(savedInstanceState)",
    """        startupDiagnosticEpochNs = System.nanoTime()
        Trace.beginSection("ECG.Activity.superOnCreate")
        super.onCreate(savedInstanceState)
        Trace.endSection()""",
    1
)
s = s.replace(
    "        tvDisplayController = TvDisplayController(this).also { it.start() }",
    """        Trace.beginSection("ECG.TvDisplayController.start")
        tvDisplayController = TvDisplayController(this).also { it.start() }
        Trace.endSection()""",
    1
)
s = s.replace(
    "        enableImmersiveMode()",
    """        Trace.beginSection("ECG.ImmersiveMode")
        enableImmersiveMode()
        Trace.endSection()""",
    1
)
s = s.replace(
    '        diagnostics.markStage("Перед setContent")\n        setContent {',
    """        diagnostics.markStage("Перед setContent")
        if (android.os.Build.VERSION.SDK_INT >= 29) {
            Trace.beginAsyncSection("ECG.Compose.FirstComposition", 1)
            Trace.beginAsyncSection("ECG.Compose.FirstLayout", 2)
            Trace.beginAsyncSection("ECG.Compose.FirstDraw", 3)
        }
        Trace.beginSection("ECG.setContent")
        setContent {""",
    1
)
s = s.replace(
    '        diagnostics.markStage("setContent вернулся")',
    '        Trace.endSection()\n        diagnostics.markStage("setContent вернулся")',
    1
)
main.write_text(s, encoding="utf-8")

# Version only the isolated diagnostic package; never touch production identity.
gradle = root / "app/build.gradle.kts"
s = gradle.read_text(encoding="utf-8")
s = s.replace("versionCode = 1333", "versionCode = 1334", 1)
s = s.replace('versionName = "1.1.221-frame-diagnostic-3"', 'versionName = "1.1.221-frame-diagnostic-4"', 1)
gradle.write_text(s, encoding="utf-8")

print("v4 tracing and Choreographer instrumentation applied")
