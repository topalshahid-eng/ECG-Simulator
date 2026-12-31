from pathlib import Path
import os

root = Path(os.environ.get("PROJECT_ROOT", ".")).resolve()
ui_path = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
gradle_path = root / "app/build.gradle.kts"
ui = ui_path.read_text(encoding="utf-8")

old_card = """                                MetricCard(
                                    "⚙",
                                    "•••",
                                    "",
                                    Modifier.width(42.dp).clickable { infoDialogSection = "metrics"; showPatternTeachingDialog = true },
                                    Color(0xFF72E8D0)
                                )
"""
if ui.count(old_card) != 1:
    raise SystemExit("Expected exactly one trailing metric-card shortcut; refusing patch")
ui = ui.replace(old_card, "", 1)

overview_anchor = """                                    Text(tr("Что схематически показано", language) + ": " + teachingInfo.second, color = Color(0xFFD4E1E8), fontSize = 13.sp)
"""
button = overview_anchor + """                                    TextButton(
                                        onClick = { infoDialogSection = "metrics" },
                                        contentPadding = PaddingValues(horizontal = 10.dp, vertical = 2.dp)
                                    ) {
                                        Text("Ещё", color = Color(0xFF72E8D0), fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                                    }
"""
if ui.count(overview_anchor) != 1:
    raise SystemExit("Could not uniquely locate the information overview")
ui = ui.replace(overview_anchor, button, 1)
ui_path.write_text(ui, encoding="utf-8")

gradle = gradle_path.read_text(encoding="utf-8")
if 'versionCode = 313' not in gradle or 'versionName = "1.1.203"' not in gradle:
    raise SystemExit("Expected 1.1.203 (313); refusing version overwrite")
gradle = gradle.replace("versionCode = 313", "versionCode = 314", 1)
gradle = gradle.replace('versionName = "1.1.203"', 'versionName = "1.1.204"', 1)
gradle_path.write_text(gradle, encoding="utf-8")
print("Moved the additional-metrics shortcut from the metric strip into the existing i-information dialog; version 1.1.204 (314).")
