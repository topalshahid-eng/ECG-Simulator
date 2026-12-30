from pathlib import Path
import zipfile

root = Path("source-project")
gradle_files = list(root.rglob("settings.gradle.kts"))
if not gradle_files:
    raise SystemExit("settings.gradle.kts not found")
project = gradle_files[0].parent

session = project / "app/src/main/java/com/example/ecgsimulator/EcgStartupRevealSession.kt"
canvas = project / "app/src/main/java/com/example/ecgsimulator/EcgCanvas.kt"
test = project / "app/src/test/java/com/example/ecgsimulator/EcgStartupRevealSessionTest.kt"
gradle = project / "app/build.gradle.kts"

p = session.read_text()
needle = "    @Synchronized\n    fun currentFrontPx(widthPx: Float): Float {"
addition = """    /** A new waveform generation must be ranged from the right edge, not the
     * previous scenario's reveal front. Check this before Canvas calculates
     * the beat range used for prewarming. */
    @Synchronized
    fun currentFrontPx(widthPx: Float, cacheGenerationKey: Any): Float {
        if (cacheGeneration != cacheGenerationKey) return widthPx.coerceAtLeast(0f)
        return currentFrontPx(widthPx)
    }

"""
if "cacheGenerationKey: Any): Float" not in p:
    if needle not in p: raise SystemExit("Session insertion point not found")
    p = p.replace(needle, addition + needle, 1)
    session.write_text(p)

p = canvas.read_text()
old = "        val currentFrontX = startupRevealSession.currentFrontPx(canvasWidth)"
new = """        // Ignore the previous scenario's completed/partial front when choosing
        // the new scenario's prewarm range. Its first beat is at the right edge.
        val currentFrontX = startupRevealSession.currentFrontPx(canvasWidth, waveformSettingsKey)"""
if new not in p:
    if old not in p: raise SystemExit("Canvas call site not found")
    p = p.replace(old, new, 1)
    canvas.write_text(p)

p = test.read_text()
needle = '        session.begin(10, 14, "waveform-new", "viewport-new")'
assertion = '        assertEquals(500f, session.currentFrontPx(500f, "waveform-new"), 0.001f)\n'
if assertion not in p:
    if needle not in p: raise SystemExit("Test insertion point not found")
    p = p.replace(needle, assertion + needle, 1)
    test.write_text(p)

p = gradle.read_text()
p = p.replace('versionCode = 282', 'versionCode = 283', 1)
p = p.replace('versionName = "1.1.172"', 'versionName = "1.1.173"', 1)
gradle.write_text(p)

(project / "RELEASE_NOTES_1.1.173.md").write_text(
    "# ECG Simulator 1.1.173\\n\\n"
    "- Fix scenario-switch reveal range: prewarming now starts from the new waveform's right-edge beat.\\n"
    "- Add a regression assertion for the new-generation front position.\\n"
    "- ECG synthesis, morphology, calibration, speed, and synchronization are unchanged.\\n"
)
print(f"Patched project: {project}")

# Trigger the 1.1.173 CI build after workflow registration.
