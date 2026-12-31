from pathlib import Path
import os, re

root = Path(os.environ["PROJECT_ROOT"])
base = root / "app/src/main/java/com/example/ecgsimulator"
adapter = base / "EcgScenarioEngineAdapters.kt"
text = adapter.read_text(encoding="utf-8")

# Keep the registry and runtime adapter in sync. This option already has
# complete-AV-block handling in the engine, but was omitted from the adapter.
old = '"Неспецифическая внутрижелудочковая задержка", "WPW (синдром Вольфа–Паркинсона–Уайта)"'
new = old + ', "Блокада ножки + AV-блокада III"'
if text.count(old) != 3:
    raise SystemExit(f"Expected exactly two conduction registry anchors, found {text.count(old)}")
text = text.replace(old, new)

old_wide = '    effectiveConduction().contains("широким QRS") || effectiveBundleBranchFinding() in setOf("БЛНПГ", "БПНПГ") ||\n        effectiveConduction() in setOf("Неспецифическая внутрижелудочковая задержка", "WPW (синдром Вольфа–Паркинсона–Уайта)")'
new_wide = '    effectiveConduction().contains("широким QRS") || effectiveBundleBranchFinding() in setOf("БЛНПГ", "БПНПГ") ||\n        effectiveConduction() in setOf("Неспецифическая внутрижелудочковая задержка", "WPW (синдром Вольфа–Паркинсона–Уайта)", "Блокада ножки + AV-блокада III")'
if text.count(old_wide) != 1:
    raise SystemExit("Wide-QRS adapter anchor mismatch")
text = text.replace(old_wide, new_wide)

adapter.write_text(text, encoding="utf-8")

gradle = root / "app/build.gradle.kts"
g = gradle.read_text(encoding="utf-8")
g, n1 = re.subn(r'versionCode\s*=\s*315', 'versionCode = 316', g, count=1)
g, n2 = re.subn(r'versionName\s*=\s*"1\.1\.205"', 'versionName = "1.1.206"', g, count=1)
if n1 != 1 or n2 != 1:
    raise SystemExit("Could not safely bump version to 1.1.206 / 316")
gradle.write_text(g, encoding="utf-8")

test = root / "app/src/test/java/com/example/ecgsimulator/CompleteBlockWithBundleBranchTest.kt"
if test.exists():
    raise SystemExit("Regression test already exists")
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class CompleteBlockWithBundleBranchTest {
    @Test
    fun bundleBranchWithCompleteAvBlockIsEnabledAndProducesWideEscapeComplexes() {
        val label = "Блокада ножки + AV-блокада III"
        assertTrue(scenarioOptionHasWaveformSupport(1, label))

        val settings = applyScenarioSelection(EcgSettings(), 1, label)
        assertEquals(label, settings.effectiveConduction())
        assertEquals(label, scenarioSelections(settings)[1])
        assertTrue(settings.hasCompleteAvBlock())
        assertTrue(settings.hasWideConductionQrs())
        assertEquals(settings.completeBlockVentricularRate, displayedHeartRate(settings), 0f)
        assertEquals(settings.completeBlockVentricularRate, waveformCycleRate(settings), 0f)
    }
}
""", encoding="utf-8")
print("Applied focused complete-AV-block + bundle-branch support and regression test")
