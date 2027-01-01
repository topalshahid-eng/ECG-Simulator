from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
base = root / "app/src/main/java/com/example/ecgsimulator"

metrics = base / "StartupFrameDiagnostics.kt"
s = metrics.read_text(encoding="utf-8")
if "import android.os.Debug" not in s:
    s = s.replace("package com.example.ecgsimulator\\n", "package com.example.ecgsimulator\\n\\nimport android.os.Debug", 1)
if "internal object StartupRenderMetrics" not in s:
    s += r"""

/** Diagnostic aggregates: one update per Canvas draw/profile, never per sample. */
internal object StartupRenderMetrics {
    private val lock = Any()
    private var epochNs = 0L
    private var canvasDraws = 0L
    private var canvasWallTotalNs = 0L
    private var canvasWallMaxNs = 0L
    private var canvasCpuTotalNs = 0L
    private var canvasCpuMaxNs = 0L
    private var waveformSamples = 0L
    private var fallbackSamples = 0L
    private var cachedSamples = 0L
    private var profileBuilds = 0L
    private var profileQueueWaitTotalNs = 0L
    private var profileQueueWaitMaxNs = 0L
    private var profileBuildWallTotalNs = 0L
    private var profileBuildWallMaxNs = 0L
    private var profileBuildCpuTotalNs = 0L
    private var profileBuildCpuMaxNs = 0L
    private val bucketDraws = LongArray(6)
    private val bucketWallNs = LongArray(6)
    private val bucketCpuNs = LongArray(6)
    private val bucketFallbackSamples = LongArray(6)
    private val bucketAllSamples = LongArray(6)

    fun threadCpuTimeNanos(): Long = try { Debug.threadCpuTimeNanos() } catch (_: RuntimeException) { -1L }

    fun reset(startedAtNs: Long) = synchronized(lock) {
        epochNs = startedAtNs
        canvasDraws = 0L; canvasWallTotalNs = 0L; canvasWallMaxNs = 0L
        canvasCpuTotalNs = 0L; canvasCpuMaxNs = 0L
        waveformSamples = 0L; fallbackSamples = 0L; cachedSamples = 0L
        profileBuilds = 0L; profileQueueWaitTotalNs = 0L; profileQueueWaitMaxNs = 0L
        profileBuildWallTotalNs = 0L; profileBuildWallMaxNs = 0L
        profileBuildCpuTotalNs = 0L; profileBuildCpuMaxNs = 0L
        bucketDraws.fill(0L); bucketWallNs.fill(0L); bucketCpuNs.fill(0L)
        bucketFallbackSamples.fill(0L); bucketAllSamples.fill(0L)
    }

    fun recordCanvasDraw(wallNs: Long, cpuNs: Long, samples: Long, fallback: Long, cached: Long) {
        val bucket = ((System.nanoTime() - epochNs) / 2_000_000_000L).toInt().coerceIn(0, 5)
        synchronized(lock) {
            canvasDraws++
            canvasWallTotalNs += wallNs.coerceAtLeast(0L); canvasWallMaxNs = maxOf(canvasWallMaxNs, wallNs)
            canvasCpuTotalNs += cpuNs.coerceAtLeast(0L); canvasCpuMaxNs = maxOf(canvasCpuMaxNs, cpuNs)
            waveformSamples += samples; fallbackSamples += fallback; cachedSamples += cached
            bucketDraws[bucket]++; bucketWallNs[bucket] += wallNs.coerceAtLeast(0L)
            bucketCpuNs[bucket] += cpuNs.coerceAtLeast(0L)
            bucketFallbackSamples[bucket] += fallback; bucketAllSamples[bucket] += samples
        }
    }

    fun recordProfileBuild(queueWaitNs: Long, wallNs: Long, cpuNs: Long) = synchronized(lock) {
        profileBuilds++
        profileQueueWaitTotalNs += queueWaitNs.coerceAtLeast(0L)
        profileQueueWaitMaxNs = maxOf(profileQueueWaitMaxNs, queueWaitNs)
        profileBuildWallTotalNs += wallNs.coerceAtLeast(0L)
        profileBuildWallMaxNs = maxOf(profileBuildWallMaxNs, wallNs)
        profileBuildCpuTotalNs += cpuNs.coerceAtLeast(0L)
        profileBuildCpuMaxNs = maxOf(profileBuildCpuMaxNs, cpuNs)
    }

    fun report(): String = synchronized(lock) {
        fun ms(ns: Long): String = String.format(java.util.Locale.US, "%.2f", ns / 1_000_000.0)
        buildString {
            appendLine("Измерение отрисовки Canvas и кэша (диагностика v5):")
            appendLine("Canvas draw вызовов: " + canvasDraws)
            appendLine("Canvas draw wall: среднее=" + ms(if (canvasDraws > 0) canvasWallTotalNs / canvasDraws else 0L) + " мс, max=" + ms(canvasWallMaxNs) + " мс")
            appendLine("Canvas draw CPU UI-потока: среднее=" + ms(if (canvasDraws > 0) canvasCpuTotalNs / canvasDraws else 0L) + " мс, max=" + ms(canvasCpuMaxNs) + " мс")
            appendLine("Точек ЭКГ: всего=" + waveformSamples + ", из готового кэша=" + cachedSamples + ", вычислено напрямую=" + fallbackSamples)
            appendLine("Доля прямых вычислений: " + (if (waveformSamples > 0) String.format(java.util.Locale.US, "%.1f", fallbackSamples * 100.0 / waveformSamples) else "0.0") + "%")
            appendLine("Построение профилей кэша: " + profileBuilds)
            appendLine("Ожидание профиля в очереди: среднее=" + ms(if (profileBuilds > 0) profileQueueWaitTotalNs / profileBuilds else 0L) + " мс, max=" + ms(profileQueueWaitMaxNs) + " мс")
            appendLine("Построение профиля: wall среднее=" + ms(if (profileBuilds > 0) profileBuildWallTotalNs / profileBuilds else 0L) + " мс, max=" + ms(profileBuildWallMaxNs) + " мс; CPU среднее=" + ms(if (profileBuilds > 0) profileBuildCpuTotalNs / profileBuilds else 0L) + " мс, max=" + ms(profileBuildCpuMaxNs) + " мс")
            appendLine("Canvas по 2-секундным интервалам (сумма по всем отведениям):")
            for (i in 0 until 6) {
                val n = bucketDraws[i]
                val samples = bucketAllSamples[i]
                val fallback = bucketFallbackSamples[i]
                appendLine((i * 2).toString() + "-" + (i * 2 + 2) + " с: draw=" + n + ", wall avg=" + ms(if (n > 0) bucketWallNs[i] / n else 0L) + " мс, CPU avg=" + ms(if (n > 0) bucketCpuNs[i] / n else 0L) + " мс, прямые точки=" + fallback + "/" + samples)
            }
        }
    }
}
"""
    metrics.write_text(s, encoding="utf-8")

cache = base / "EcgWaveformCache.kt"
s = cache.read_text(encoding="utf-8")
if "fallbackSampleCountInFrame" not in s:
    s = s.replace(
        "        private var profileResolved = false\n\n        // A sampler is retained",
        """        private var profileResolved = false
        var fallbackSampleCountInFrame: Long = 0L
            private set
        var cachedSampleCountInFrame: Long = 0L
            private set

        // A sampler is retained""", 1
    )
    s = s.replace(
        "        fun beginFrame() {\n            profileResolved = false\n        }",
        """        fun beginFrame() {
            profileResolved = false
            fallbackSampleCountInFrame = 0L
            cachedSampleCountInFrame = 0L
        }""", 1
    )
    s = s.replace(
        "            if (profile != null) return interpolate(profile, safePhase)\n            // Do not substitute",
        """            if (profile != null) {
                cachedSampleCountInFrame++
                return interpolate(profile, safePhase)
            }
            fallbackSampleCountInFrame++
            // Do not substitute""", 1
    )

if "StartupRenderMetrics.recordProfileBuild" not in s:
    s = s.replace("import java.util.concurrent.ArrayBlockingQueue\n", "import android.os.Debug\nimport java.util.concurrent.ArrayBlockingQueue\n", 1)
    s = s.replace(
        "        val task = object : Runnable {\n            override fun run() {",
        """        val scheduledAtNs = System.nanoTime()
        val task = object : Runnable {
            override fun run() {""", 1
    )
    s = s.replace(
        "                    val built = profileBuilderForTest?.invoke(beatNo) ?: buildProfile(beatNo)\n                    // A running task",
        """                    val buildStartedNs = System.nanoTime()
                    val buildCpuStartedNs = StartupRenderMetrics.threadCpuTimeNanos()
                    val built = profileBuilderForTest?.invoke(beatNo) ?: buildProfile(beatNo)
                    StartupRenderMetrics.recordProfileBuild(
                        buildStartedNs - scheduledAtNs,
                        System.nanoTime() - buildStartedNs,
                        (StartupRenderMetrics.threadCpuTimeNanos() - buildCpuStartedNs).takeIf { buildCpuStartedNs >= 0L && it >= 0L } ?: 0L
                    )
                    // A running task""", 1
    )
cache.write_text(s, encoding="utf-8")

canvas = base / "EcgCanvas.kt"
s = canvas.read_text(encoding="utf-8")
if "StartupRenderMetrics.recordCanvasDraw" not in s:
    if "import android.os.Debug\n" not in s:
        s = s.replace("package com.example.ecgsimulator\n", "package com.example.ecgsimulator\n\nimport android.os.Debug\n", 1)
    s = s.replace(
        "    Canvas(cachedGridModifier) {\n        waveformFrameSampler.beginFrame()",
        """    Canvas(cachedGridModifier) {
        val renderWallStartNs = System.nanoTime()
        val renderCpuStartNs = StartupRenderMetrics.threadCpuTimeNanos()
        waveformFrameSampler.beginFrame()""", 1
    )
    old = """            labelTop + 11.5.dp.toPx(),
            labelPaint
        )
    }
}"""
    new = """            labelTop + 11.5.dp.toPx(),
            labelPaint
        )
        StartupRenderMetrics.recordCanvasDraw(
            System.nanoTime() - renderWallStartNs,
            (StartupRenderMetrics.threadCpuTimeNanos() - renderCpuStartNs).takeIf { renderCpuStartNs >= 0L && it >= 0L } ?: 0L,
            sampleCount.toLong() + 1L,
            waveformFrameSampler.fallbackSampleCountInFrame,
            waveformFrameSampler.cachedSampleCountInFrame
        )
    }
}"""
    if s.count(old) != 1:
        raise SystemExit("Canvas draw end anchor mismatch; refusing unsafe patch.")
    s = s.replace(old, new, 1)
canvas.write_text(s, encoding="utf-8")

main = base / "MainActivity.kt"
s = main.read_text(encoding="utf-8")
s = s.replace(
    "        startupDiagnosticEpochNs = System.nanoTime()\n",
    "        startupDiagnosticEpochNs = System.nanoTime()\n        StartupRenderMetrics.reset(startupDiagnosticEpochNs)\n", 1
)
main.write_text(s, encoding="utf-8")

s = metrics.read_text(encoding="utf-8")
needle = '                appendLine("Самые медленные кадры (до 8):")'
if 'append(StartupRenderMetrics.report())' not in s:
    s = s.replace(needle, '                append(StartupRenderMetrics.report())\n                appendLine("Самые медленные кадры (до 8):")', 1)
metrics.write_text(s, encoding="utf-8")

gradle = root / "app/build.gradle.kts"
s = gradle.read_text(encoding="utf-8")
if 'versionName = "1.1.221-frame-diagnostic-4"' not in s:
    raise SystemExit("Expected v4 diagnostic identity was not found.")
s = s.replace("versionCode = 1334", "versionCode = 1335", 1)
s = s.replace('versionName = "1.1.221-frame-diagnostic-4"', 'versionName = "1.1.221-frame-diagnostic-5"', 1)
gradle.write_text(s, encoding="utf-8")
print("v5 Canvas CPU/wall timing, cache fallback counters and profile-build timing applied.")
