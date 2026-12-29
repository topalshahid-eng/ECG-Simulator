from pathlib import Path
import os
root=Path(os.environ["PROJECT_ROOT"])
p=root/"app/src/main/java/com/example/ecgsimulator/EcgModels.kt"
s=p.read_text(encoding="utf-8")
old='''internal fun EcgSettings.selectedScenarioOptionId(
    group: EcgScenarioGroupId
): EcgScenarioOptionId? = selectedScenarioOptionIds().getOrNull(group.legacyIndex)
'''
new='''// Resolve a group from its named persisted field instead of relying on the
// historical six-slot list order. The legacy list remains available to adapters.
private fun EcgSettings.legacyScenarioValue(group: EcgScenarioGroupId): String = when (group) {
    EcgScenarioGroupId.RHYTHM -> scenarioRhythm
    EcgScenarioGroupId.CONDUCTION -> scenarioConduction
    EcgScenarioGroupId.AXIS -> scenarioAxis
    EcgScenarioGroupId.MORPHOLOGY -> scenarioMorphology
    EcgScenarioGroupId.ELECTROLYTE -> scenarioElectrolyte
    EcgScenarioGroupId.PACING -> scenarioPacing
}

internal fun EcgSettings.selectedScenarioOptionId(
    group: EcgScenarioGroupId
): EcgScenarioOptionId? = EcgScenarioOptionId.fromLegacy(group, legacyScenarioValue(group).ifBlank {
    // Preserve the established fallback semantics for empty legacy fields.
    scenarioSelections(this).getOrNull(group.legacyIndex)
})
'''
if new in s: print("already applied")
elif old not in s: raise SystemExit("typed accessor block not found")
else:
 s=s.replace(old,new,1)
 p.write_text(s,encoding="utf-8")
 print("migrated typed accessor to named settings fields")
