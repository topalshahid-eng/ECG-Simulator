from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
ui_path = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
audio_path = root / "app/src/main/java/com/example/ecgsimulator/EcgMonitorAudio.kt"
source = ui_path.read_text(encoding="utf-8")

start_marker = "    // Reuse one audio generator for the lifetime of this composition."
end_marker = "    var showTvConnectionDialog by rememberSaveable { mutableStateOf(false) }"
if start_marker not in source or end_marker not in source:
    raise SystemExit("Audio extraction anchors not found in EcgUi.kt")

start = source.index(start_marker)
end = source.index(end_marker, start)
block = source[start:end]
if "ToneGenerator" not in block or "shouldEmitVentricularQrsBeep" not in block:
    raise SystemExit("Unexpected audio block; refusing partial extraction")

replacement = """    EcgMonitorAudioCue(
        running = running,
        appInForeground = appInForeground,
        settings = settings,
        simulationTimeMs = traceSimulationTimeMs,
        simulationTimeFractionMs = traceSimulationTimeFractionMs
    )
"""
source = source[:start] + replacement + source[end:]
ui_path.write_text(source, encoding="utf-8")

audio_source = """package com.example.ecgsimulator

import android.media.AudioManager
import android.media.ToneGenerator
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.State
import androidx.compose.runtime.remember
import androidx.compose.runtime.withFrameNanos
import kotlin.math.floor

/**
 * Owns the monitor QRS audio cue and its Android audio resource.
 * Kept outside the main screen composable so UI state orchestration and
 * audio lifecycle can be reviewed independently.
 */
@Composable
internal fun EcgMonitorAudioCue(
    running: Boolean,
    appInForeground: Boolean,
    settings: EcgSettings,
    simulationTimeMs: State<Long>,
    simulationTimeFractionMs: State<Float>
) {
    // Reuse one audio generator for the lifetime of this composition.
    // STREAM_MUSIC follows Android's active audio route (phone speaker or TV).
    val toneGenerator = remember {
        runCatching { ToneGenerator(AudioManager.STREAM_MUSIC, 78) }.getOrNull()
    }
    DisposableEffect(toneGenerator) {
        onDispose { runCatching { toneGenerator?.release() } }
    }

    // Emit a short monitor-style cue at each modeled ventricular QRS.
    LaunchedEffect(running, appInForeground, settings) {
        if (!running || !appInForeground) return@LaunchedEffect
        val tone = toneGenerator
        try {
            var lastBeepCycle = Long.MIN_VALUE
            while (running && appInForeground) {
                withFrameNanos { }
                val rate = if (isPacingScenario(settings)) settings.pacingRate
                    else displayedHeartRate(settings.heartRate, settings.rhythm, settings.completeBlockVentricularRate)
                if (!rate.isFinite() || rate <= 0f) return@LaunchedEffect
                val safeRate = rate.coerceIn(1f, 240f)
                val rrMs = 60000.0 / safeRate.toDouble()
                val nowMs = simulationTimeMs.value.toDouble() +
                    simulationTimeFractionMs.value.toDouble()
                val cycle = floor(nowMs / rrMs).toLong()
                val phase = (nowMs - cycle * rrMs) / rrMs
                val beatNo = Math.floorMod(cycle, Int.MAX_VALUE.toLong()).toInt()
                val qrsPhase = ventricularQrsPhase(settings, beatNo)
                if (lastBeepCycle == Long.MIN_VALUE) {
                    // Do not emit a misleading beep when playback starts mid-beat.
                    lastBeepCycle = cycle
                } else if (qrsPhase == null) {
                    // Advance over a beat that has no ventricular activation.
                    lastBeepCycle = cycle
                } else if (shouldEmitVentricularQrsBeep(lastBeepCycle, cycle, phase, qrsPhase)) {
                    runCatching { tone?.startTone(ToneGenerator.TONE_PROP_BEEP2, 85) }
                    lastBeepCycle = cycle
                }
            }
        } finally {
            runCatching { tone?.stopTone() }
        }
    }
}
"""
audio_path.write_text(audio_source, encoding="utf-8")
print("Extracted monitor audio cue")
