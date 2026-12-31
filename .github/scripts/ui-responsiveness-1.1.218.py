from pathlib import Path
import os

root = Path(os.environ.get("PROJECT_ROOT", "."))
ui_file = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
source = ui_file.read_text(encoding="utf-8")

replacements = [
    (
        '    var simulationTimeMs by rememberSaveable { mutableLongStateOf(preferenceStore.readSimulationTimeMs()) }\n    // High-frequency trace clock is observed only during Canvas drawing.\n    // This prevents a 60 Hz animation tick from recomposing the full control UI.\n    val traceSimulationTimeMs = remember { mutableLongStateOf(simulationTimeMs) }',
        '    // Keep the persisted clock as a stable state holder. Reading its value in this\n    // root composable subscribed the entire screen (including the six scenario menus)\n    // to 10 Hz clock updates. The Canvas reads the separate trace clock during draw.\n    val simulationTimeMs = rememberSaveable { mutableLongStateOf(preferenceStore.readSimulationTimeMs()) }\n    val traceSimulationTimeMs = remember { mutableLongStateOf(simulationTimeMs.longValue) }'
    ),
    ('if (nextTraceTimeMs - simulationTimeMs >= 100L)', 'if (nextTraceTimeMs - simulationTimeMs.longValue >= 100L)'),
    ('simulationTimeMs = nextTraceTimeMs', 'simulationTimeMs.longValue = nextTraceTimeMs'),
    ('preferenceStore.writeSimulationTimeMs(latestSimulationTimeMs)', 'preferenceStore.writeSimulationTimeMs(latestSimulationTimeMs.longValue)'),
    ('preferenceStore.writeLifecycleState(latestRunning, latestSimulationTimeMs, latestTvMode, latestDisplayStyle, latestSelectedLead)', 'preferenceStore.writeLifecycleState(latestRunning, latestSimulationTimeMs.longValue, latestTvMode, latestDisplayStyle, latestSelectedLead)'),
    ('PacingStatusStrip(settings, running, simulationTimeMs)', 'PacingStatusStrip(settings, running, simulationTimeMs.longValue)')
]
for old, new in replacements:
    count = source.count(old)
    assert count == 1, f"Expected one occurrence, got {count}: {old[:100]}"
    source = source.replace(old, new)
ui_file.write_text(source, encoding="utf-8")

gradle = root / "app/build.gradle.kts"
build = gradle.read_text(encoding="utf-8")
assert 'versionCode = 327' in build and 'versionName = "1.1.217"' in build
build = build.replace('versionCode = 327', 'versionCode = 328').replace('versionName = "1.1.217"', 'versionName = "1.1.218"')
gradle.write_text(build, encoding="utf-8")

notes = root / "RELEASE_NOTES_1.1.218.md"
notes.write_text("""# ECG Simulator 1.1.218

- Removed an unnecessary 10 Hz whole-screen Compose recomposition caused by reading the persisted simulation clock in the root UI.
- The ECG Canvas continues to observe its dedicated high-frequency trace clock during drawing.
- Scenario picker, dropdown menus and other controls no longer need to recompose on every persisted-clock update.
- ECG waveform equations, scenario catalogue, metrics and layout are unchanged.
""", encoding="utf-8")
