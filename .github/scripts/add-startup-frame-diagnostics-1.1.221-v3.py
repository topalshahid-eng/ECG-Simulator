from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: add-startup-frame-diagnostics.py SOURCE_PROJECT_DIR")
root = Path(sys.argv[1]).resolve()

collector = root / "app/src/main/java/com/example/ecgsimulator/StartupFrameDiagnostics.kt"
collector.write_text(r'''package com.example.ecgsimulator
import android.app.Activity
import android.os.Handler
import android.os.HandlerThread
import android.os.Looper
import android.os.SystemClock
import android.view.FrameMetrics
import android.view.Window
import java.util.Locale

/** Short startup-only frame sample for the isolated diagnostic APK. */
internal class StartupFrameDiagnostics(activity: Activity, private val started: Long, private val onReport: (String) -> Unit) {
    private data class SlowFrame(val elapsedMs: Double, val totalNs: Long, val deadlineNs: Long, val drawNs: Long, val unknownNs: Long, val commandNs: Long, val gpuNs: Long, val swapNs: Long, val callbackAgeNs: Long, val vsyncLateNs: Long, val firstDraw: Boolean)
    private val window = activity.window
    private val main = Handler(Looper.getMainLooper())
    private val worker = HandlerThread("EcgFrameMetrics").apply { start() }
    private val callback = Handler(worker.looper)
    // FrameMetrics timestamps are CLOCK_MONOTONIC; use System.nanoTime() for the same time base.
    private val stageEvents = ArrayList<Pair<String, Long>>()
    fun markStage(name: String) { synchronized(lock) { if (!stopped && stageEvents.none { it.first == name }) stageEvents.add(name to System.nanoTime()) } }
    private val lock = Any()
    private val samples = LongArray(2048)
    private val bucketCounts = IntArray(6)
    private val bucketTotals = LongArray(6)
    private val bucketCommands = LongArray(6)
    private val bucketGpus = LongArray(6)
    private val bucketDraws = LongArray(6)
    private val bucketUnknowns = LongArray(6)
    private val bucketSwaps = LongArray(6)
    private val bucketMax = LongArray(6)
    private val callbackAges = LongArray(2048)
    private val vsyncLatenessSamples = LongArray(2048)
    private val slowFrames = ArrayList<SlowFrame>()
    private var vsyncLatenessCount = 0
    private var vsyncLatenessTotal = 0L
    private var vsyncLatenessMax = 0L
    private var firstDrawCount = 0
    private var firstDrawTotal = 0L
    private var firstDrawMax = 0L
    private var missingIntendedVsyncCount = 0
    private var preEpochFrames = 0
    private val bucketCallbackAgeTotals = LongArray(6)
    private val bucketCallbackAgeCounts = IntArray(6)
    private val bucketCallbackAgeMax = LongArray(6)
    private val bucketCallbackAgeSamples = Array(6) { LongArray(512) }
    private val bucketMissed = IntArray(6)
    private val bucketSamples = Array(6) { LongArray(512) }
    private var count = 0
    private var total = 0L
    private var draw = 0L
    private var layout = 0L
    private var sync = 0L
    private var commandIssue = 0L
    private var swapBuffers = 0L
    private var animation = 0L
    private var inputHandling = 0L
    private var gpu = 0L
    private var unknownDelay = 0L
    private var max = 0L
    private var missed = 0
    private var missedTwice = 0
    private var dropped = 0L
    private var callbackAgeTotal = 0L
    private var callbackAgeMax = 0L
    private var callbackAgeCount = 0
    private var negativeClockDeltas = 0
    private var firstIntendedSinceStartMs = -1.0
    private var firstFrameMs = -1.0
    private var stopped = false

    private val listener = Window.OnFrameMetricsAvailableListener { _, metrics, droppedSinceLast ->
        val intendedVsyncNs = metrics.getMetric(FrameMetrics.INTENDED_VSYNC_TIMESTAMP)
        val callbackReceivedNs = System.nanoTime()
        val callbackAgeNs = if (intendedVsyncNs > 0L) callbackReceivedNs - intendedVsyncNs else -1L
        val frame = metrics.getMetric(FrameMetrics.TOTAL_DURATION).coerceAtLeast(0L)
        val drawFrame = metrics.getMetric(FrameMetrics.DRAW_DURATION).coerceAtLeast(0L)
        val layoutFrame = metrics.getMetric(FrameMetrics.LAYOUT_MEASURE_DURATION).coerceAtLeast(0L)
        val syncFrame = metrics.getMetric(FrameMetrics.SYNC_DURATION).coerceAtLeast(0L)
        val commandFrame = metrics.getMetric(FrameMetrics.COMMAND_ISSUE_DURATION).coerceAtLeast(0L)
        val swapFrame = metrics.getMetric(FrameMetrics.SWAP_BUFFERS_DURATION).coerceAtLeast(0L)
        val animationFrame = metrics.getMetric(FrameMetrics.ANIMATION_DURATION).coerceAtLeast(0L)
        val inputFrame = metrics.getMetric(FrameMetrics.INPUT_HANDLING_DURATION).coerceAtLeast(0L)
        val gpuFrame = metrics.getMetric(FrameMetrics.GPU_DURATION).coerceAtLeast(0L)
        val unknownFrame = metrics.getMetric(FrameMetrics.UNKNOWN_DELAY_DURATION).coerceAtLeast(0L)
        val deadline = metrics.getMetric(FrameMetrics.DEADLINE).takeIf { it > 0L } ?: 16_666_667L
        val firstDraw = metrics.getMetric(FrameMetrics.FIRST_DRAW_FRAME) == 1L
        val vsyncTimestampNs = metrics.getMetric(FrameMetrics.VSYNC_TIMESTAMP)
        val vsyncLateNs = if (intendedVsyncNs > 0L && vsyncTimestampNs > 0L) (vsyncTimestampNs - intendedVsyncNs).coerceAtLeast(0L) else -1L
        val elapsed = (callbackReceivedNs - started) / 1_000_000.0
        synchronized(lock) {
            if (!stopped) {
                if (firstFrameMs < 0.0) firstFrameMs = elapsed
                if (firstDraw) { firstDrawCount++; firstDrawTotal += frame; if (frame > firstDrawMax) firstDrawMax = frame }
                if (vsyncLateNs >= 0L && vsyncLatenessCount < vsyncLatenessSamples.size) { vsyncLatenessSamples[vsyncLatenessCount++] = vsyncLateNs; vsyncLatenessTotal += vsyncLateNs; if (vsyncLateNs > vsyncLatenessMax) vsyncLatenessMax = vsyncLateNs }
                if (count < samples.size) samples[count++] = frame
                var bucket: Int
                if (intendedVsyncNs > 0L) {
                    val frameElapsedNs = intendedVsyncNs - started
                    if (firstIntendedSinceStartMs < 0.0) firstIntendedSinceStartMs = frameElapsedNs / 1_000_000.0
                    if (frameElapsedNs < 0L) preEpochFrames++
                    bucket = if (frameElapsedNs < 0L) (elapsed / 2_000.0).toInt().coerceIn(0, 5) else (frameElapsedNs / 2_000_000_000L).toInt().coerceIn(0, 5)
                    if (bucketCounts[bucket] < bucketSamples[bucket].size) bucketSamples[bucket][bucketCounts[bucket]++] = frame
                    if (callbackAgeNs >= 0L) {
                        bucketCallbackAgeTotals[bucket] += callbackAgeNs
                        val callbackIndex = bucketCallbackAgeCounts[bucket]
                        if (callbackIndex < bucketCallbackAgeSamples[bucket].size) {
                            bucketCallbackAgeSamples[bucket][callbackIndex] = callbackAgeNs
                            bucketCallbackAgeCounts[bucket]++
                        }
                        if (callbackAgeNs > bucketCallbackAgeMax[bucket]) bucketCallbackAgeMax[bucket] = callbackAgeNs
                    } else {
                        negativeClockDeltas++
                    }
                } else {
                    // Older API/device fallback: keep the frame, but do not mislabel callback time as VSYNC time.
                    missingIntendedVsyncCount++
                    bucket = (elapsed / 2_000.0).toInt().coerceIn(0, 5)
                    if (bucketCounts[bucket] < bucketSamples[bucket].size) bucketSamples[bucket][bucketCounts[bucket]++] = frame
                }
                if (callbackAgeNs >= 0L && callbackAgeCount < callbackAges.size) {
                    callbackAges[callbackAgeCount++] = callbackAgeNs
                    callbackAgeTotal += callbackAgeNs
                    if (callbackAgeNs > callbackAgeMax) callbackAgeMax = callbackAgeNs
                }
                bucketTotals[bucket] += frame
                bucketCommands[bucket] += commandFrame
                bucketGpus[bucket] += gpuFrame
                bucketDraws[bucket] += drawFrame
                bucketUnknowns[bucket] += unknownFrame
                bucketSwaps[bucket] += swapFrame
                if (frame > bucketMax[bucket]) bucketMax[bucket] = frame
                total += frame
                draw += drawFrame
                layout += layoutFrame
                sync += syncFrame
                commandIssue += commandFrame
                swapBuffers += swapFrame
                animation += animationFrame
                inputHandling += inputFrame
                gpu += gpuFrame
                unknownDelay += unknownFrame
                if (frame > max) max = frame
                if (frame > deadline) { missed++; bucketMissed[bucket]++ }
                if (frame > deadline * 2L) missedTwice++
                if (frame > deadline || frame > 50_000_000L) {
                    val frameElapsedMs = if (intendedVsyncNs > started) (intendedVsyncNs - started) / 1_000_000.0 else elapsed
                    val sample = SlowFrame(frameElapsedMs, frame, deadline, drawFrame, unknownFrame, commandFrame, gpuFrame, swapFrame, callbackAgeNs, vsyncLateNs, firstDraw)
                    if (slowFrames.size < 8) slowFrames.add(sample) else { val minIndex = slowFrames.indices.minByOrNull { slowFrames[it].totalNs } ?: -1; if (minIndex >= 0 && frame > slowFrames[minIndex].totalNs) slowFrames[minIndex] = sample }
                }
                dropped += droppedSinceLast.toLong()
            }
        }
    }
    private val finishRunnable = Runnable { finish() }

    fun start() {
        window.addOnFrameMetricsAvailableListener(listener, callback)
        main.postDelayed(finishRunnable, 12_000L)
    }

    fun cancel() {
        synchronized(lock) {
            if (stopped) return
            stopped = true
        }
        main.removeCallbacks(finishRunnable)
        window.removeOnFrameMetricsAvailableListener(listener)
        worker.quitSafely()
    }

    private fun finish() {
        val report = synchronized(lock) {
            if (stopped) return
            stopped = true
            val sorted = samples.copyOf(count)
            sorted.sort()
            val p95 = if (count > 0) sorted[((count * 95 + 99) / 100 - 1).coerceIn(0, count - 1)] else 0L
            val sortedCallbackAges = callbackAges.copyOf(callbackAgeCount)
            val sortedVsyncLateness = vsyncLatenessSamples.copyOf(vsyncLatenessCount)
            sortedVsyncLateness.sort()
            val vsyncLatenessP95 = if (vsyncLatenessCount > 0) sortedVsyncLateness[((vsyncLatenessCount * 95 + 99) / 100 - 1).coerceIn(0, vsyncLatenessCount - 1)] else 0L
            sortedCallbackAges.sort()
            val callbackAgeP95 = if (callbackAgeCount > 0) sortedCallbackAges[((callbackAgeCount * 95 + 99) / 100 - 1).coerceIn(0, callbackAgeCount - 1)] else 0L
            fun ms(value: Long) = String.format(Locale.US, "%.1f", value / 1_000_000.0)
            val avg = if (count > 0) total / count else 0L
            val avgDraw = if (count > 0) draw / count else 0L
            val avgLayout = if (count > 0) layout / count else 0L
            val avgSync = if (count > 0) sync / count else 0L
            val avgCommand = if (count > 0) commandIssue / count else 0L
            val avgSwap = if (count > 0) swapBuffers / count else 0L
            val avgAnimation = if (count > 0) animation / count else 0L
            val avgInput = if (count > 0) inputHandling / count else 0L
            val avgGpu = if (count > 0) gpu / count else 0L
            val avgUnknown = if (count > 0) unknownDelay / count else 0L
            buildString {
                appendLine("Окно измерения: первые 12 секунд после запуска")
                appendLine("Кадров получено: " + count)
                appendLine("До получения первого callback: " + if (firstFrameMs >= 0) String.format(Locale.US, "%.1f мс", firstFrameMs) else "нет данных")
                appendLine("Первый intended VSYNC относительно старта: " + if (firstIntendedSinceStartMs >= 0) String.format(Locale.US, "%.1f мс", firstIntendedSinceStartMs) else "нет данных")
                appendLine("Возраст отчёта при callback (intended VSYNC → callback): среднее=" + (if (callbackAgeCount > 0) ms(callbackAgeTotal / callbackAgeCount) else "нет данных") + " мс, P95=" + ms(callbackAgeP95) + " мс, max=" + ms(callbackAgeMax) + " мс")
                appendLine("Отрицательных разниц часов (проверка clock basis): " + negativeClockDeltas)
                appendLine("Кадров без intended VSYNC: " + missingIntendedVsyncCount)
                appendLine("Кадров до эпохи замера (учтены по времени callback): " + preEpochFrames)
                appendLine("Этапы запуска (мс от входа в onCreate):")
                stageEvents.forEach { (name, time) -> appendLine(name + ": " + String.format(Locale.US, "%.1f мс", (time - started) / 1_000_000.0)) }
                appendLine("FIRST_DRAW_FRAME: кадров=" + firstDrawCount + ", среднее=" + (if (firstDrawCount > 0) ms(firstDrawTotal / firstDrawCount) else "нет данных") + " мс, max=" + ms(firstDrawMax) + " мс")
                appendLine("Опоздание фактического VSYNC относительно intended: среднее=" + (if (vsyncLatenessCount > 0) ms(vsyncLatenessTotal / vsyncLatenessCount) else "нет данных") + " мс, P95=" + ms(vsyncLatenessP95) + " мс, max=" + ms(vsyncLatenessMax) + " мс")
                appendLine("Среднее время кадра: " + ms(avg) + " мс")
                appendLine("95-й процентиль кадра: " + ms(p95) + " мс")
                appendLine("Самый долгий кадр: " + ms(max) + " мс")
                appendLine("Кадры дольше своего deadline: " + missed)
                appendLine("Кадры дольше 2× deadline: " + missedTwice)
                appendLine("Среднее draw: " + ms(avgDraw) + " мс")
                appendLine("Среднее layout/measure: " + ms(avgLayout) + " мс")
                appendLine("Среднее sync: " + ms(avgSync) + " мс")
                appendLine("Среднее command issue: " + ms(avgCommand) + " мс")
                appendLine("Среднее swap buffers: " + ms(avgSwap) + " мс")
                appendLine("Среднее animation: " + ms(avgAnimation) + " мс")
                appendLine("Среднее input handling: " + ms(avgInput) + " мс")
                appendLine("Среднее GPU duration: " + ms(avgGpu) + " мс")
                appendLine("Среднее unknown delay: " + ms(avgUnknown) + " мс")
                appendLine()
                appendLine("Разбивка по 2-секундным интервалам от старта (по INTENDED_VSYNC_TIMESTAMP):")
                for (i in 0 until 6) {
                    val n = bucketCounts[i]
                    val bucketSorted = bucketSamples[i].copyOf(n)
                    bucketSorted.sort()
                    val callbackAgeN = bucketCallbackAgeCounts[i]
                    val bucketCallbackSorted = bucketCallbackAgeSamples[i].copyOf(callbackAgeN)
                    bucketCallbackSorted.sort()
                    val bucketCallbackP95 = if (callbackAgeN > 0) bucketCallbackSorted[((callbackAgeN * 95 + 99) / 100 - 1).coerceIn(0, callbackAgeN - 1)] else 0L
                    val bucketCallbackAvg = if (callbackAgeN > 0) bucketCallbackAgeTotals[i] / callbackAgeN else 0L
                    val bucketP95 = if (n > 0) bucketSorted[((n * 95 + 99) / 100 - 1).coerceIn(0, n - 1)] else 0L
                    val bucketAvg = if (n > 0) bucketTotals[i] / n else 0L
                    val bucketCommandAvg = if (n > 0) bucketCommands[i] / n else 0L
                    val bucketGpuAvg = if (n > 0) bucketGpus[i] / n else 0L
                    val bucketDrawAvg = if (n > 0) bucketDraws[i] / n else 0L
                    val bucketUnknownAvg = if (n > 0) bucketUnknowns[i] / n else 0L
                    val bucketSwapAvg = if (n > 0) bucketSwaps[i] / n else 0L
                    appendLine("${i * 2}-${i * 2 + 2} с: кадров=$n, среднее=${ms(bucketAvg)} мс, P95=${ms(bucketP95)} мс, max=${ms(bucketMax[i])} мс, draw=${ms(bucketDrawAvg)} мс, unknown=${ms(bucketUnknownAvg)} мс, command=${ms(bucketCommandAvg)} мс, GPU=${ms(bucketGpuAvg)} мс, swap=${ms(bucketSwapAvg)} мс, callback-age avg=${ms(bucketCallbackAvg)} мс, P95=${ms(bucketCallbackP95)} мс, max=${ms(bucketCallbackAgeMax[i])} мс, >deadline=${bucketMissed[i]}")
                }
                appendLine("Самые медленные кадры (до 8):")
                slowFrames.sortedByDescending { it.totalNs }.forEachIndexed { index, f ->
                    appendLine("#" + (index + 1) + ": t=" + String.format(Locale.US, "%.1f", f.elapsedMs) + " мс, total=" + ms(f.totalNs) + ", deadline=" + ms(f.deadlineNs) + ", firstDraw=" + f.firstDraw + ", draw=" + ms(f.drawNs) + ", unknown=" + ms(f.unknownNs) + ", command=" + ms(f.commandNs) + ", GPU=" + ms(f.gpuNs) + ", swap=" + ms(f.swapNs) + ", vsync-late=" + (if (f.vsyncLateNs >= 0L) ms(f.vsyncLateNs) else "n/a") + ", callback-age=" + (if (f.callbackAgeNs >= 0L) ms(f.callbackAgeNs) else "n/a"))
                }
                appendLine("Пропущено callback-отчётов Android: " + dropped)
                appendLine()
                append("Сделайте снимок этого окна и пришлите его для сравнения запусков.")
            }
        }
        main.removeCallbacks(finishRunnable)
        window.removeOnFrameMetricsAvailableListener(listener)
        worker.quitSafely()
        onReport(report)
    }
}
''', encoding="utf-8")

main = root / "app/src/main/java/com/example/ecgsimulator/MainActivity.kt"
s = main.read_text(encoding="utf-8")
assert "startupFrameDiagnostics" not in s
s = s.replace(
    "    private lateinit var tvDisplayController: TvDisplayController\n",
    "    private lateinit var tvDisplayController: TvDisplayController\n    private val startupDiagnosticReport = mutableStateOf<String?>(null)\n    private var startupFrameDiagnostics: StartupFrameDiagnostics? = null
    private var startupDiagnosticEpochNs: Long = 0L\n",
    1
)
s = s.replace(
    "        enableImmersiveMode()\n        setContent { EcgSimulatorApp(tvDisplayController) }\n",
    """        enableImmersiveMode()
        startupFrameDiagnostics = StartupFrameDiagnostics(this) { report ->
            startupDiagnosticReport.value = report
        }.also { it.start() }
        setContent { EcgSimulatorApp(tvDisplayController, startupDiagnosticReport.value) }
""",
    1
)
s = s.replace(
    "    override fun onDestroy() {\n        if (::tvDisplayController.isInitialized) tvDisplayController.release()\n",
    "    override fun onDestroy() {\n        startupFrameDiagnostics?.cancel()\n        if (::tvDisplayController.isInitialized) tvDisplayController.release()\n",
    1
)
main.write_text(s, encoding="utf-8")

ui = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
s = ui.read_text(encoding="utf-8")
assert "startupDiagnosticReport: String? = null" not in s
s = s.replace(
    "internal fun EcgSimulatorApp(tvDisplayController: TvDisplayController) {",
    "internal fun EcgSimulatorApp(tvDisplayController: TvDisplayController, startupDiagnosticReport: String? = null, startupStage: (String) -> Unit = {}) {",
    1
)
needle = "    val context = LocalContext.current\n"
assert needle in s
s = s.replace(needle, needle + """    var showStartupDiagnostic by remember(startupDiagnosticReport) {
        mutableStateOf(startupDiagnosticReport != null)
    }
""", 1)
marker = "    Surface(Modifier.fillMaxSize().onGloballyPositioned { startupStage("Compose: первый layout завершён") }.drawWithContent { drawContent(); startupStage("Compose: первый draw завершён") }, color = Color(0xFF08131D)) {\n"
assert marker in s
dialog = """    if (startupDiagnosticReport != null && showStartupDiagnostic && !showStartupWarning) {
        AlertDialog(
            onDismissRequest = { showStartupDiagnostic = false },
            title = { Text("Замер плавности запуска") },
            text = { Text(startupDiagnosticReport, modifier = Modifier.heightIn(max = 220.dp).verticalScroll(rememberScrollState())) },
            confirmButton = {
                TextButton(onClick = {
                    val clipboard = context.getSystemService(android.content.ClipboardManager::class.java)
                    clipboard.setPrimaryClip(android.content.ClipData.newPlainText("ECG startup report", startupDiagnosticReport))
                }) { Text("Копировать отчёт") }
            },
            dismissButton = {
                TextButton(onClick = { showStartupDiagnostic = false }) { Text("Закрыть") }
            }
        )
    }
"""
s = s.replace(marker, dialog + marker, 1)
ui.write_text(s, encoding="utf-8")

gradle = root / "app/build.gradle.kts"
s = gradle.read_text(encoding="utf-8")
assert 'applicationId = "com.example.ecgsimulator"' in s
assert "versionCode = 331" in s
assert 'versionName = "1.1.221"' in s
s = s.replace('applicationId = "com.example.ecgsimulator"', 'applicationId = "com.example.ecgsimulator.framediagnostic"', 1)
s = s.replace("versionCode = 331", "versionCode = 1333", 1)
s = s.replace('versionName = "1.1.221"', 'versionName = "1.1.221-frame-diagnostic-3"', 1)
marker = "    buildFeatures {\n"
assert marker in s
s = s.replace(marker, """    buildTypes {
        getByName("release") {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("debug")
        }
    }
""" + marker, 1)
gradle.write_text(s, encoding="utf-8")

manifest = root / "app/src/main/AndroidManifest.xml"
ms = manifest.read_text(encoding="utf-8")
assert 'android:label="ECG Simulator"' in ms
ms = ms.replace('android:label="ECG Simulator"', 'android:label="ECG Simulator (Startup Diagnostic v3)"', 1)
manifest.write_text(ms, encoding="utf-8")
print("Startup frame diagnostics prepared.")
