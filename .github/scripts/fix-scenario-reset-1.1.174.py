from pathlib import Path

root = Path("source-project")
projects = list(root.rglob("settings.gradle.kts"))
if not projects:
    raise SystemExit("settings.gradle.kts not found")
project = projects[0].parent

selection = project / "app/src/main/java/com/example/ecgsimulator/EcgScenarioSelection.kt"
tests = project / "app/src/test/java/com/example/ecgsimulator/ScenarioConflictMatrixTest.kt"
gradle = project / "app/build.gradle.kts"

p = selection.read_text(encoding="utf-8")
old = '    val electrolyteFindings = setOf("Гиперкалиемия — умеренная", "Гиперкалиемия — выраженная", "Гиперкалиемия — синусоида", "Гипокалиемия", "Гипокальциемия", "Гиперкальциемия", "Синдром удлинённого QT", "Синдром укороченного QT")'
new = '    val electrolyteFindings = scenarioGroups[4].options.drop(1).toSet()'
if old in p:
    p = p.replace(old, new, 1)
elif new not in p:
    raise SystemExit("Electrolyte classification insertion point not found")

old = '''        if (current == defaultValue || current.isBlank()) continue
        val blockedByHigher = if (dominant >= 0 && dominant != index) {'''
new = '''        // Default options are real state transitions, not no-ops: they must
        // clear the corresponding engine parameters as well as the picker label.
        if (current.isBlank()) continue
        val isDefault = current == defaultValue
        val blockedByHigher = if (isDefault) false else if (dominant >= 0 && dominant != index) {'''
if old in p:
    p = p.replace(old, new, 1)
elif new not in p:
    raise SystemExit("Default transition insertion point not found")

old = '''            3 -> if (current in supportedFindings) result = result.copy(finding = current)
            4 -> if (current in supportedFindings) result = result.copy(
                finding = current,
                qt = when (current) { "Синдром удлинённого QT" -> 520f; "Синдром укороченного QT" -> 300f; else -> result.qt }
            ) else if (current == "Без электролитных изменений" && result.finding in setOf("Гиперкалиемия — умеренная", "Гиперкалиемия — выраженная", "Гиперкалиемия — синусоида", "Гипокалиемия", "Гипокальциемия", "Гиперкальциемия", "Синдром удлинённого QT", "Синдром укороченного QT")) {
                result = result.copy(finding = "Без дополнительных изменений")
            }'''
new = '''            3 -> if (current == "Без дополнительных изменений") {
                if (result.finding in scenarioGroups[3].options.drop(1).toSet()) {
                    result = result.copy(finding = "Без дополнительных изменений")
                }
            } else if (current in supportedFindings) {
                result = result.copy(finding = current)
            }
            4 -> if (current == "Без электролитных изменений") {
                if (result.finding in scenarioGroups[4].options.drop(1).toSet()) {
                    val resetQt = result.finding in setOf("Синдром удлинённого QT", "Синдром укороченного QT")
                    result = result.copy(
                        finding = "Без дополнительных изменений",
                        qt = if (resetQt) 400f else result.qt
                    )
                }
            } else if (current in supportedFindings) {
                result = result.copy(
                    finding = current,
                    qt = when (current) { "Синдром удлинённого QT" -> 520f; "Синдром укороченного QT" -> 300f; else -> result.qt }
                )
            }'''
if old in p:
    p = p.replace(old, new, 1)
elif new not in p:
    raise SystemExit("Morphology/electrolyte branch not found")
selection.write_text(p, encoding="utf-8")

t = tests.read_text(encoding="utf-8")
if "clearingElectrolyteScenarioResetsRenderedFindingAndLongQt" not in t:
    marker = '    @Test fun invalidGroupAndSameGroupPairsAreSafe() {'
    addition = '''    @Test fun clearingElectrolyteScenarioResetsRenderedFindingAndLongQt() {
        val hyperkalemia = applyScenarioSelection(EcgSettings(), 4, "Гиперкалиемия — умеренная")
        assertEquals("Гиперкалиемия — умеренная", hyperkalemia.finding)
        val cleared = applyScenarioSelection(hyperkalemia, 4, "Без электролитных изменений")
        assertEquals("Без электролитных изменений", scenarioSelections(cleared)[4])
        assertEquals("Без дополнительных изменений", cleared.finding)

        val longQt = applyScenarioSelection(EcgSettings(), 4, "Синдром удлинённого QT")
        assertEquals(520f, longQt.qt, 0f)
        val normalQt = applyScenarioSelection(longQt, 4, "Без электролитных изменений")
        assertEquals("Без дополнительных изменений", normalQt.finding)
        assertEquals(400f, normalQt.qt, 0f)
    }

    @Test fun clearingOtherScenarioGroupsResetsTheirEngineParameters() {
        val morphology = applyScenarioSelection(EcgSettings(), 3, "ИМпST передний")
        val normalMorphology = applyScenarioSelection(morphology, 3, "Без дополнительных изменений")
        assertEquals("Без дополнительных изменений", normalMorphology.finding)
        val electrolyte = applyScenarioSelection(EcgSettings(), 4, "Гиперкалиемия — умеренная")
        val keepElectrolyte = applyScenarioSelection(electrolyte, 3, "Без дополнительных изменений")
        assertEquals("Гиперкалиемия — умеренная", keepElectrolyte.finding)

        val axis = applyScenarioSelection(EcgSettings(), 2, "Отклонение ЭОС влево")
        val normalAxis = applyScenarioSelection(axis, 2, "Нормальная ЭОС")
        assertEquals(60f, normalAxis.axis, 0f)

        val avBlock = applyScenarioSelection(EcgSettings(), 1, "AV-блокада III")
        val noBlock = applyScenarioSelection(avBlock, 1, "Без блокады")
        assertEquals("Синусовый ритм", noBlock.rhythm)

        val paced = applyScenarioSelection(EcgSettings(), 5, "DDD")
        val unpaced = applyScenarioSelection(paced, 5, "Без стимуляции")
        assertEquals("Синусовый ритм", unpaced.rhythm)
        assertFalse(isPacingScenario(unpaced))
    }

    @Test fun allElectrolyteCatalogOptionsAreRecognizedAsElectrolyteSelections() {
        val settings = EcgSettings(finding = "Гипомагниемия")
        assertEquals("Гипомагниемия", scenarioSelections(settings)[4])
        assertEquals("Без дополнительных изменений", scenarioSelections(settings)[3])
    }

'''
    if marker not in t: raise SystemExit("Test insertion point not found")
    t = t.replace(marker, addition + marker, 1)
    tests.write_text(t, encoding="utf-8")

g = gradle.read_text(encoding="utf-8")
g = g.replace("versionCode = 283", "versionCode = 284", 1)
g = g.replace('versionName = "1.1.173"', 'versionName = "1.1.174"', 1)
gradle.write_text(g, encoding="utf-8")

(project / "RELEASE_NOTES_1.1.174.md").write_text(
    "# ECG Simulator 1.1.174\n\n"
    "- Reset the rendered ECG finding when a pathology group is explicitly cleared.\n"
    "- Reset QT to baseline when long-/short-QT scenario is cleared.\n"
    "- Keep morphology and electrolyte reset operations scoped to their own group.\n"
    "- Recognize the full electrolyte catalog when reconstructing legacy selections.\n"
    "- Add regression tests for clearing electrolyte, morphology, axis, conduction, and pacing selections.\n",
    encoding="utf-8"
)
print("Patched 1.1.173 source to 1.1.174.")
