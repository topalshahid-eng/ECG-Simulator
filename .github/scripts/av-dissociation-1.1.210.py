from pathlib import Path
import os
root = Path(os.environ.get("PROJECT_ROOT", "source-project"))

def rep(rel, old, new, count=1):
    path = root / rel
    source = path.read_text(encoding="utf-8")
    actual = source.count(old)
    if actual < count:
        raise SystemExit(f"anchor missing {rel}: {old!r}; count={actual}, expected={count}")
    path.write_text(source.replace(old, new, count), encoding="utf-8")

A = "app/src/main/java/com/example/ecgsimulator/EcgScenarioEngineAdapters.kt"
rep(A, '"Феномен WPW (интермиттирующий)"\n)',
    '"Феномен WPW (интермиттирующий)", "AV-диссоциация"\n)')
rep(A, '"Феномен WPW (интермиттирующий)"\n        )',
    '"Феномен WPW (интермиттирующий)", "AV-диссоциация"\n        )')
rep(A, 'effectiveConduction() == "Блокада ножки + AV-блокада III"',
    'effectiveConduction() in setOf("Блокада ножки + AV-блокада III", "AV-диссоциация")')

T = "app/src/test/java/com/example/ecgsimulator/CompleteBlockWithBundleBranchTest.kt"
insert = '''\n    @Test\n    fun avDissociationSelectedAsConductionUsesIndependentAtrialAndVentricularRates() {\n        val label = "AV-диссоциация"\n        assertTrue(scenarioOptionHasWaveformSupport(1, label))\n\n        val settings = applyScenarioSelection(EcgSettings(), 1, label)\n        assertEquals(label, settings.effectiveConduction())\n        assertTrue(settings.hasCompleteAvBlock())\n        assertEquals(settings.completeBlockVentricularRate, displayedHeartRate(settings), 0f)\n        assertEquals(settings.completeBlockVentricularRate, waveformCycleRate(settings), 0f)\n\n        val independent = settings.copy(completeBlockAtrialRate = 75f)\n        val phaseA = completeBlockAtrialPhase(0, 0.25f, independent.completeBlockAtrialRate, independent.completeBlockVentricularRate)\n        val phaseB = completeBlockAtrialPhase(1, 0.25f, settings.completeBlockAtrialRate, settings.completeBlockVentricularRate)\n        assertTrue("Atrial phase must progress independently of ventricular beat timing", phaseA != phaseB)\n    }\n'''
rep(T, '\n}', insert + '\n}')

G = "app/build.gradle.kts"
rep(G, "versionCode = 319", "versionCode = 320")
rep(G, 'versionName = "1.1.209"', 'versionName = "1.1.210"')
print("Registered AV dissociation as a conduction scenario using the existing complete-block timing model.")
