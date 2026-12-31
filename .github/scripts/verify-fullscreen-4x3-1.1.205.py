from pathlib import Path
import sys
root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
ui = (root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt").read_text()
canvas = (root / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt").read_text()
activity = (root / "app/src/main/java/com/example/ecgsimulator/MainActivity.kt").read_text()
gradle = (root / "app/build.gradle.kts").read_text()
checks = {
    "landscape root disables vertical scrolling": "if (compactLandscape) Modifier\n                        else Modifier.windowInsetsPadding(WindowInsets.safeDrawing)\n                            .verticalScroll(rememberScrollState())" in ui,
    "immersive system bars hidden": "controller.hide(WindowInsetsCompat.Type.systemBars())" in activity,
    "transient bars can be swiped in": "BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE" in activity,
    "ECG panel takes remaining height": ".then(if (compactLandscape) Modifier.weight(1f) else Modifier)" in ui,
    "lead grid receives remaining height": "modifier = if (compactLandscape) Modifier.weight(1f) else Modifier" in ui,
    "landscape grid fills container": "if (compactLandscape) Modifier.fillMaxSize() else Modifier.fillMaxWidth()" in canvas,
    "three ECG rows divide available height": "Modifier.fillMaxWidth().then(if (compactLandscape) Modifier.weight(1f) else Modifier)" in canvas,
    "each landscape trace fills its cell": "if (compactLandscape) Modifier.fillMaxSize() else Modifier.fillMaxWidth().height(traceHeight)" in canvas,
    "12-lead layout remains four columns": "compactLandscape && leads.size == 12" in canvas and "4\n        } else when" in canvas,
    "version 1.1.205 / 315": 'versionCode = 315' in gradle and 'versionName = "1.1.205"' in gradle,
}
for label, ok in checks.items():
    print(("PASS" if ok else "FAIL") + ": " + label)
if not all(checks.values()):
    raise SystemExit(1)
print(f"PASS: {len(checks)} layout/version checks")
