from pathlib import Path

ROOT = Path("source-project")
BASE = ROOT / "app/src/main/java/com/example/ecgsimulator"
TESTS = ROOT / "app/src/test/java/com/example/ecgsimulator"
BUILD = ROOT / "app/build.gradle.kts"

selection = BASE / "EcgScenarioSelection.kt"
source = selection.read_text()
start = source.index("// Compatibility adapter for older callers and saved-state labels.")
wrapper = source.index("internal fun applyScenarioSelection(settings: EcgSettings, group: Int, value: String): EcgSettings {", start)
end = source.index("\n}", wrapper) + 2
legacy_adapter = source[wrapper:end]
selection.write_text(source[:start].rstrip() + "\n")

# Keep legacy string setup only as test-fixture convenience. Production callers
# already use EcgScenarioOptionId and no compatibility adapter ships in the APK.
test_support = TESTS / "EcgScenarioSelectionTestSupport.kt"
if test_support.exists():
    raise SystemExit("Test support file already exists")
test_support.write_text("""package com.example.ecgsimulator

// Test-only adapter for concise legacy-label fixtures. Production code must
// select scenarios with EcgScenarioOptionId.
""" + legacy_adapter + "\n")

build = BUILD.read_text()
if 'versionCode = 376' not in build or 'versionName = "1.1.266"' not in build:
    raise SystemExit("Expected source version 1.1.266/376")
BUILD.write_text(build.replace("versionCode = 376", "versionCode = 377", 1).replace(
    'versionName = "1.1.266"', 'versionName = "1.1.267"', 1
))

print("Removed the legacy String/Int selection adapter from production; retained it only in test sources; version 1.1.267/377.")
