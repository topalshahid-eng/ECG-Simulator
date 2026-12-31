from pathlib import Path
import os, zipfile, tempfile, shutil

root = Path(os.environ.get("PROJECT_ROOT", "source-project"))
def edit(rel, replacements):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    for old, new in replacements:
        if old not in s:
            raise SystemExit(f"Anchor not found in {rel}: {old[:100]!r}")
        s = s.replace(old, new, 1)
    p.write_text(s, encoding="utf-8")

adapter = "app/src/main/java/com/example/ecgsimulator/EcgScenarioEngineAdapters.kt"
edit(adapter, [
('    "Неспецифическая внутрижелудочковая задержка", "WPW (синдром Вольфа–Паркинсона–Уайта)", "Блокада ножки + AV-блокада III"\n',
 '    "Неспецифическая внутрижелудочковая задержка", "WPW (синдром Вольфа–Паркинсона–Уайта)", "Блокада ножки + AV-блокада III", "Синдром укороченного PR"\n'),
('            "Неспецифическая внутрижелудочковая задержка", "WPW (синдром Вольфа–Паркинсона–Уайта)", "Блокада ножки + AV-блокада III"\n',
 '            "Неспецифическая внутрижелудочковая задержка", "WPW (синдром Вольфа–Паркинсона–Уайта)", "Блокада ножки + AV-блокада III", "Синдром укороченного PR"\n')
])
timing = "app/src/main/java/com/example/ecgsimulator/EcgRhythmTiming.kt"
edit(timing, [
('    settings.effectiveConduction() == "WPW (синдром Вольфа–Паркинсона–Уайта)" -> 105f\n',
 '    settings.effectiveConduction() == "WPW (синдром Вольфа–Паркинсона–Уайта)" -> 105f\n    settings.effectiveConduction() == "Синдром укороченного PR" -> 110f\n')
])
wave = "app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt"
edit(wave, [
('        s.effectiveConduction() == "WPW (синдром Вольфа–Паркинсона–Уайта)" -> 105f\n',
 '        s.effectiveConduction() == "WPW (синдром Вольфа–Паркинсона–Уайта)" -> 105f\n        s.effectiveConduction() == "Синдром укороченного PR" -> 110f\n')
])
test = "app/src/test/java/com/example/ecgsimulator/ScenarioConflictMatrixTest.kt"
edit(test, [
('    @Test fun firstDegreeAvBlockRaisesPrAndWideCompleteBlockIsBroad() {\n',
 '''    @Test fun shortPrConductionOptionUsesShortPrWithoutPreexcitationOrWideQrs() {
        val shortPr = applyScenarioSelection(EcgSettings(), 1, "Синдром укороченного PR")
        assertTrue(scenarioOptionHasWaveformSupport(1, "Синдром укороченного PR"))
        assertEquals("Синдром укороченного PR", shortPr.effectiveConduction())
        assertEquals(110f, effectivePrMs(shortPr), 0f)
        assertFalse(shortPr.hasWideConductionQrs())
        assertTrue(scenarioGroups[1].options.contains("Синдром укороченного PR"))
    }

    @Test fun firstDegreeAvBlockRaisesPrAndWideCompleteBlockIsBroad() {
''')
])
gradle = root / "app/build.gradle.kts"
s=gradle.read_text(encoding="utf-8")
s=s.replace('versionCode = 317','versionCode = 318',1).replace('versionName = "1.1.207"','versionName = "1.1.208"',1)
gradle.write_text(s,encoding="utf-8")
print("Applied short-PR model: 110 ms, narrow QRS, no WPW delta-wave path; added regression test; version 1.1.208.")
