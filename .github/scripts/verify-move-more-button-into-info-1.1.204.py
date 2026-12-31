from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
ui = (root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt").read_text(encoding="utf-8")
gradle = (root / "app/build.gradle.kts").read_text(encoding="utf-8")
assert 'MetricCard(\n                                    "⚙"' not in ui, "Trailing metric shortcut remains"
assert 'Modifier.width(42.dp).clickable { infoDialogSection = "metrics"' not in ui, "Trailing shortcut click target remains"
assert 'Text("Ещё", color = Color(0xFF72E8D0)' in ui, "Ещё button was not moved into the info dialog"
assert 'onClick = { infoDialogSection = "metrics" }' in ui, "Ещё does not open metric selection"
assert 'if (infoDialogSection == "metrics")' in ui, "Metric selection section missing"
assert 'versionCode = 314' in gradle and 'versionName = "1.1.204"' in gradle, "Unexpected version"
print("PASS: trailing card shortcut removed; Ещё button is inside the i-dialog and opens metric selection; metric section retained; 1.1.204 (314).")
