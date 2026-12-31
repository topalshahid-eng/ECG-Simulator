from pathlib import Path
import os

root = Path(os.environ.get("PROJECT_ROOT", "source-project"))
test = root / "app/src/test/java/com/example/ecgsimulator/ScenarioPickerOptionSpecificEnablementTest.kt"
source = test.read_text(encoding="utf-8")
anchor = """    @Test
    fun unsupportedCandidateRemainsDisabled() {
"""
addition = """    @Test
    fun unsupportedConductionOptionsRemainGreyUntilTheirOwnWaveformModelsExist() {
        val intentionallyUnsupported = listOf(
            "БЛНПГ + БПНПГ (бифасцикулярная)",
            "WPW + AV-блокада I",
            "WPW + БЛНПГ",
            "WPW + БПНПГ",
            "Синдром Lown–Ganong–Levine (LGL)",
            "AV-диссоциация с захватом (capture beats)",
            "AV-диссоциация с синтезом (fusion beats)",
            "Феномен сверхнормальной проводимости"
        )
        for (label in intentionallyUnsupported) {
            val option = EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.CONDUCTION, label)!!
            assertFalse("Unsupported conduction option must stay grey: $label", scenarioOptionHasWaveformSupport(option))
            assertFalse("Unsupported conduction option must not be selectable: $label", scenarioOptionIsEnabled(option, emptyMap()))
            assertTrue("Keep the option visible in the catalog: $label", scenarioGroups[1].options.contains(label))
        }
    }

"""
if source.count(anchor) != 1:
    raise SystemExit("Expected exactly one unsupportedCandidate test anchor")
test.write_text(source.replace(anchor, addition + anchor, 1), encoding="utf-8")

gradle = root / "app/build.gradle.kts"
source = gradle.read_text(encoding="utf-8")
if source.count("versionCode = 320") != 1 or source.count('versionName = "1.1.210"') != 1:
    raise SystemExit("Unexpected base version; refusing unsafe bump")
source = source.replace("versionCode = 320", "versionCode = 321", 1)
source = source.replace('versionName = "1.1.210"', 'versionName = "1.1.211"', 1)
gradle.write_text(source, encoding="utf-8")
print("Added a conduction picker safety matrix; preserved all eight unsupported catalog options as visible but disabled.")
