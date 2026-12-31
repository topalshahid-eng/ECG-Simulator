from pathlib import Path
import os

root = Path(os.environ.get("PROJECT_ROOT", "."))
cache_file = root / "app/src/main/java/com/example/ecgsimulator/EcgWaveformCache.kt"
source = cache_file.read_text(encoding="utf-8")
old = '''                { task ->
                    Thread(task, "ECG-waveform-cache").apply {
                        isDaemon = true
                        priority = Thread.NORM_PRIORITY
                    }
                },'''
new = '''                { task ->
                    Thread({
                        // Keep profile synthesis below the UI/render workload on
                        // mid-range phones. A one-step lower Android thread
                        // priority preserves background progress without letting
                        // 12-lead cache warm-up compete equally with frame drawing.
                        runCatching {
                            android.os.Process.setThreadPriority(
                                android.os.Process.THREAD_PRIORITY_DEFAULT + 1
                            )
                        }
                        task.run()
                    }, "ECG-waveform-cache").apply {
                        isDaemon = true
                        priority = Thread.NORM_PRIORITY
                    }
                },'''
assert source.count(old) == 1, "Expected exactly one waveform worker ThreadFactory"
cache_file.write_text(source.replace(old, new), encoding="utf-8")

gradle = root / "app/build.gradle.kts"
build = gradle.read_text(encoding="utf-8")
assert 'versionCode = 326' in build and 'versionName = "1.1.216"' in build
build = build.replace('versionCode = 326', 'versionCode = 327').replace('versionName = "1.1.216"', 'versionName = "1.1.217"')
gradle.write_text(build, encoding="utf-8")

notes = root / "RELEASE_NOTES_1.1.217.md"
notes.write_text("""# ECG Simulator 1.1.217

- Reduced CPU scheduling priority of background waveform-profile synthesis by one Android priority step.
- Kept waveform equations, profile resolution, animation clock, sampling density, and UI unchanged.
- Intended to reduce contention between 12-lead cache warm-up and foreground drawing on mid-range devices.
- Performance must still be confirmed on the Samsung A23.
""", encoding="utf-8")
