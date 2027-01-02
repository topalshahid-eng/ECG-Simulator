from pathlib import Path

ROOT = Path("source-project")
BUILD = ROOT / "app/build.gradle.kts"
UI = ROOT / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
DIALOG = ROOT / "app/src/main/java/com/example/ecgsimulator/EcgInfoDialog.kt"

build = BUILD.read_text()
if 'versionName = "1.1.253"' not in build or "versionCode = 363" not in build:
    raise SystemExit("Unexpected base version; expected 1.1.253/363")

ui = UI.read_text()
call = """                EcgInfoDialog(
                    visible = showPatternTeachingDialog, settings = settings,
"""
if ui.count(call) != 1:
    raise SystemExit("Expected exactly one EcgInfoDialog call")
ui = ui.replace(call, """                EcgInfoDialog(
                    visible = showPatternTeachingDialog,
                    settings = settings,
""", 1)
UI.write_text(ui)

dialog = DIALOG.read_text()
signature = """internal fun EcgInfoDialog(
    settings: EcgSettings,
"""
if dialog.count(signature) != 1:
    raise SystemExit("Unexpected EcgInfoDialog signature")
dialog = dialog.replace(signature, """internal fun EcgInfoDialog(
    visible: Boolean,
    settings: EcgSettings,
""", 1)
opening = """) {
                    androidx.compose.ui.window.Dialog(onDismissRequest = { onClose() }) {
"""
if dialog.count(opening) != 1:
    raise SystemExit("Unexpected EcgInfoDialog body")
dialog = dialog.replace(opening, """) {
    if (!visible) return
    androidx.compose.ui.window.Dialog(onDismissRequest = { onClose() }) {
""", 1)
DIALOG.write_text(dialog)

BUILD.write_text(build.replace("versionCode = 363", "versionCode = 364").replace(
    'versionName = "1.1.253"', 'versionName = "1.1.254"'
))

# Source-level regression assertions: the dialog receives the explicit UI state
# and does not create a Dialog while that state is false.
ui_check = UI.read_text()
dialog_check = DIALOG.read_text()
assert "visible = showPatternTeachingDialog" in ui_check
assert "visible: Boolean" in dialog_check
assert "if (!visible) return" in dialog_check
assert "Dialog(onDismissRequest = { onClose() })" in dialog_check
print("Info dialog visibility guard verified; version 1.1.254 (364).")
