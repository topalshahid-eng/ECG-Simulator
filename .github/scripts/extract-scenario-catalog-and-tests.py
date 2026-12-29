from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
base = root / "app/src/main/java/com/example/ecgsimulator"
source = base / "ScenarioPicker.kt"
target = base / "EcgScenarioCatalog.kt"
text = source.read_text(encoding="utf-8")
start_marker = "internal data class ScenarioGroup(val title: String, val options: List<String>)"
end_marker = "\n@Composable\ninternal fun ScenarioPicker("
if start_marker not in text or end_marker not in text:
    raise SystemExit("Scenario catalog extraction anchors not found; source left unchanged")
start = text.index(start_marker)
end = text.index(end_marker, start)
block = text[start:end].rstrip() + "\n"
if target.exists():
    raise SystemExit("EcgScenarioCatalog.kt already exists; refusing to overwrite")
target.write_text(
    "package com.example.ecgsimulator\n\n"
    "// Canonical six-group scenario catalog, independent of Compose UI.\n"
    + block,
    encoding="utf-8"
)
source.write_text(text[:start] + text[end:], encoding="utf-8")

test = root / "app/src/test/java/com/example/ecgsimulator/EcgScenarioCatalogTest.kt"
if test.exists():
    raise SystemExit("EcgScenarioCatalogTest.kt already exists; catalog extracted but refusing to overwrite tests")
test.write_text("""package com.example.ecgsimulator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test

class EcgScenarioCatalogTest {
    @Test
    fun catalogContainsSixOrderedNonEmptyGroups() {
        assertEquals(6, scenarioGroups.size)
        assertEquals(EcgScenarioGroupId.values().size, scenarioGroups.size)
        scenarioGroups.forEachIndexed { index, group ->
            assertTrue(group.title.isNotBlank())
            assertFalse(group.options.isEmpty())
            assertEquals(index, EcgScenarioGroupId.values()[index].legacyIndex)
        }
    }

    @Test
    fun catalogOptionsAreUniqueAndResolveToTypedIdentities() {
        scenarioGroups.forEachIndexed { index, group ->
            assertEquals(group.title, group.options.size, group.options.distinct().size)
            group.options.forEach { option ->
                assertNotNull(EcgScenarioOptionId.fromLegacy(EcgScenarioGroupId.values()[index], option))
            }
        }
    }

    @Test
    fun catalogRetainsBroadEducationalCoverage() {
        assertTrue(scenarioGroups.sumOf { it.options.size } >= 180)
    }
}
""", encoding="utf-8")
print("Extracted the six-group scenario catalog and added catalog integrity/typed-identity tests")
