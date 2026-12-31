from pathlib import Path
import os
root=Path(os.environ.get("PROJECT_ROOT", "source-project"))
def rep(rel, old, new, count=1):
 p=root/rel; s=p.read_text(encoding="utf-8")
 if s.count(old)<count: raise SystemExit(f"anchor missing {rel}: {old[:100]!r} count={s.count(old)}")
 s=s.replace(old,new,count); p.write_text(s,encoding="utf-8")
A="app/src/main/java/com/example/ecgsimulator/EcgScenarioEngineAdapters.kt"
adapter_path = root / A
adapter_text = adapter_path.read_text(encoding="utf-8")
short_pr = '"Синдром укороченного PR"'
if adapter_text.count(short_pr) != 2:
    raise SystemExit(f"Expected two short-PR registrations, found {adapter_text.count(short_pr)}")
adapter_text = adapter_text.replace(short_pr, short_pr + ', "Феномен WPW (интермиттирующий)"')
adapter_path.write_text(adapter_text, encoding="utf-8")
needle="internal fun EcgSettings.hasWideConductionQrs(): Boolean =\n"
helper='''internal fun EcgSettings.hasIntermittentWpwPreexcitation(beatNo: Int): Boolean =
    effectiveConduction() == "Феномен WPW (интермиттирующий)" && Math.floorMod(beatNo, 2) == 0

'''
rep(A,needle,helper+needle)
T="app/src/main/java/com/example/ecgsimulator/EcgRhythmTiming.kt"
rep(T, '    settings.effectiveConduction() == "WPW (синдром Вольфа–Паркинсона–Уайта)" -> 105f\n', '    settings.effectiveConduction() == "WPW (синдром Вольфа–Паркинсона–Уайта)" -> 105f\n    settings.hasIntermittentWpwPreexcitation(beatNo) -> 105f\n')
W="app/src/main/java/com/example/ecgsimulator/EcgWaveform.kt"
rep(W, 's.hasWideConductionQrs() || hyperKSevere', 's.hasWideConductionQrs() || s.hasIntermittentWpwPreexcitation(beatNo) || hyperKSevere')
rep(W, 's.hasWideConductionQrs() || hyperKSevere ||', 's.hasWideConductionQrs() || s.hasIntermittentWpwPreexcitation(beatNo) || hyperKSevere ||')
rep(W, '        s.effectiveConduction() == "WPW (синдром Вольфа–Паркинсона–Уайта)" -> 105f\n', '        s.effectiveConduction() == "WPW (синдром Вольфа–Паркинсона–Уайта)" -> 105f\n        s.hasIntermittentWpwPreexcitation(beatNo) -> 105f\n')
rep(W, '    val wpw = conduction == "WPW (синдром Вольфа–Паркинсона–Уайта)"\n', '    val wpw = conduction == "WPW (синдром Вольфа–Паркинсона–Уайта)" || s.hasIntermittentWpwPreexcitation(beatNo)\n')
Q="app/src/main/java/com/example/ecgsimulator/EcgQrsMeasurement.kt"
rep(Q, '        settings.hasWideConductionQrs() ||\n', '        settings.hasWideConductionQrs() || settings.hasIntermittentWpwPreexcitation(beatNo) ||\n')
TEST="app/src/test/java/com/example/ecgsimulator/ScenarioConflictMatrixTest.kt"
needle='    @Test fun electrolyteExpansionOptionsHaveDedicatedWaveformSupport() {\n'
insert='''    @Test fun intermittentWpwAlternatesBetweenPreexcitedAndNormalConductionBeats() {
        val intermittent = applyScenarioSelection(EcgSettings(), 1, "Феномен WPW (интермиттирующий)")
        assertTrue(scenarioOptionHasWaveformSupport(1, "Феномен WPW (интермиттирующий)"))
        assertEquals("Феномен WPW (интермиттирующий)", intermittent.effectiveConduction())
        assertTrue(intermittent.hasIntermittentWpwPreexcitation(0))
        assertFalse(intermittent.hasIntermittentWpwPreexcitation(1))
        assertTrue(intermittent.hasIntermittentWpwPreexcitation(2))
        assertEquals(105f, effectivePrMs(intermittent, 0), 0f)
        assertEquals(intermittent.pr, effectivePrMs(intermittent, 1), 0f)
        assertFalse(intermittent.hasWideConductionQrs())
        assertTrue(scenarioGroups[1].options.contains("Феномен WPW (интермиттирующий)"))
        val rrMs = 60000f / waveformCycleRate(intermittent)
        val preexcitedWidth = qrsPhaseWidth(intermittent.qrs, rrMs, 1.65f, intermittent.qrsWidthScale)
        val normalWidth = qrsPhaseWidth(intermittent.qrs, rrMs, 1.0f, intermittent.qrsWidthScale)
        assertTrue("Pre-excited beats should use a wider QRS morphology", preexcitedWidth > normalWidth)
    }

'''
rep(TEST,needle,insert+needle)
G="app/build.gradle.kts"
rep(G,"versionCode = 318","versionCode = 319")
rep(G,'versionName = "1.1.208"','versionName = "1.1.209"')
print("Applied intermittent WPW beat-to-beat model, QRS measurement and regression test.")
