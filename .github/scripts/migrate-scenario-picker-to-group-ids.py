from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
base = root / "app/src/main/java/com/example/ecgsimulator"
catalog = base / "EcgScenarioCatalog.kt"
models = base / "EcgModels.kt"
picker = base / "ScenarioPicker.kt"
ui = base / "EcgUi.kt"

c = catalog.read_text(encoding="utf-8")
if "internal val scenarioGroupById:" not in c:
    c = c.rstrip() + """

// Stable typed lookup used by UI and domain code; legacy ordering is isolated here.
internal val scenarioGroupById: Map<EcgScenarioGroupId, ScenarioGroup> =
    EcgScenarioGroupId.values().zip(scenarioGroups).toMap()
"""
    catalog.write_text(c, encoding="utf-8")

m = models.read_text(encoding="utf-8")
old = "val options = scenarioGroups.getOrNull(group.legacyIndex)?.options ?: return null"
new = "val options = scenarioGroupById[group]?.options ?: return null"
if old in m:
    models.write_text(m.replace(old, new, 1), encoding="utf-8")
elif new not in m:
    raise SystemExit("Typed option lookup did not match")

picker.write_text("""package com.example.ecgsimulator

import android.content.res.Configuration
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
internal fun ScenarioPicker(
    selected: Map<EcgScenarioGroupId, EcgScenarioOptionId>,
    language: String,
    onSelect: (EcgScenarioOptionId) -> Unit
) {
    var expandedGroup by remember { mutableStateOf<EcgScenarioGroupId?>(null) }
    val groups = EcgScenarioGroupId.values().toList()
    val dominant = selected.values.firstOrNull(::scenarioIsDominant)
    val priority = listOf(
        EcgScenarioGroupId.RHYTHM, EcgScenarioGroupId.CONDUCTION,
        EcgScenarioGroupId.MORPHOLOGY, EcgScenarioGroupId.ELECTROLYTE,
        EcgScenarioGroupId.PACING, EcgScenarioGroupId.AXIS
    )
    val shortTitles = mapOf(
        EcgScenarioGroupId.RHYTHM to "Ритм",
        EcgScenarioGroupId.CONDUCTION to "Провод.",
        EcgScenarioGroupId.AXIS to "ЭОС",
        EcgScenarioGroupId.MORPHOLOGY to "Морф.",
        EcgScenarioGroupId.ELECTROLYTE to "Электр.",
        EcgScenarioGroupId.PACING to "Стим."
    )
    val defaults = mapOf(
        EcgScenarioGroupId.RHYTHM to "Синусовый ритм",
        EcgScenarioGroupId.CONDUCTION to "Без блокады",
        EcgScenarioGroupId.AXIS to "Нормальная ЭОС",
        EcgScenarioGroupId.MORPHOLOGY to "Без дополнительных изменений",
        EcgScenarioGroupId.ELECTROLYTE to "Без электролитных изменений",
        EcgScenarioGroupId.PACING to "Без стимуляции"
    )
    val compact = LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE

    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(if (compact) 2.dp else 5.dp)) {
        groups.chunked(6).forEach { rowGroups ->
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(if (compact) 3.dp else 5.dp)) {
                rowGroups.forEach { groupId ->
                    val group = scenarioGroupById.getValue(groupId)
                    val current = selected[groupId]
                    val dominantOverride = dominant != null && dominant.group != groupId && scenarioConflict(dominant, current)
                    val overridingGroup = if (dominantOverride) dominant?.group else priority
                        .takeWhile { it != groupId }
                        .firstOrNull { higher ->
                            val high = selected[higher]
                            high != null && high.legacyLabel != defaults[higher] && scenarioConflict(high, current)
                        }
                    Column(Modifier.weight(1f)) {
                        Box {
                            AssistChip(
                                onClick = { expandedGroup = if (expandedGroup == groupId) null else groupId },
                                modifier = Modifier.fillMaxWidth().then(if (compact) Modifier.heightIn(min = 28.dp, max = 28.dp) else Modifier),
                                label = {
                                    Column {
                                        Text(scenarioText(shortTitles[groupId] ?: group.title, language), fontSize = if (compact) 8.sp else 10.sp, maxLines = 1)
                                        Text(scenarioText(current?.legacyLabel.orEmpty(), language), fontSize = if (compact) 7.sp else 8.sp, maxLines = 1, color = Color(0xFF72E8D0))
                                    }
                                },
                                colors = AssistChipDefaults.assistChipColors(labelColor = if (overridingGroup != null) Color.Gray else Color.White)
                            )
                            DropdownMenu(
                                expanded = expandedGroup == groupId,
                                onDismissRequest = { expandedGroup = null },
                                modifier = Modifier.heightIn(max = 360.dp)
                            ) {
                                DropdownMenuItem(
                                    text = { Text(scenarioText(group.title, language), fontWeight = FontWeight.Bold, fontSize = 12.sp) },
                                    onClick = { expandedGroup = null }, enabled = false
                                )
                                group.options.forEach { label ->
                                    val option = EcgScenarioOptionId.fromLegacy(groupId, label)
                                    val conflict = selected.values.any { other -> other.group != groupId && scenarioConflict(option, other) }
                                    val disabled = overridingGroup != null || (conflict && !scenarioIsDominant(option))
                                    DropdownMenuItem(
                                        text = {
                                            Text(
                                                scenarioText(label.removeSuffix("*"), language) + if (scenarioIsDominant(option)) " *" else "",
                                                fontSize = 11.sp,
                                                color = if (current == option) Color(0xFF55E6C1) else Color.Unspecified
                                            )
                                        },
                                        onClick = { option?.let(onSelect); expandedGroup = null },
                                        enabled = !disabled
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
""", encoding="utf-8")

u = ui.read_text(encoding="utf-8")
old_call = "selected = scenarioSelections(settings),"
new_call = "selected = settings.selectedScenarioOptionIdsByGroup(),"
if old_call in u:
    ui.write_text(u.replace(old_call, new_call, 1), encoding="utf-8")
elif new_call not in u:
    raise SystemExit("ScenarioPicker call site not found")

test = root / "app/src/test/java/com/example/ecgsimulator/EcgScenarioCatalogTest.kt"
t = test.read_text(encoding="utf-8")
name = "typedCatalogLookupCoversEveryStableGroupWithoutOrderDrift"
if name not in t:
    addition = """
    @Test
    fun typedCatalogLookupCoversEveryStableGroupWithoutOrderDrift() {
        assertEquals(EcgScenarioGroupId.values().size, scenarioGroupById.size)
        EcgScenarioGroupId.values().forEachIndexed { index, groupId ->
            assertEquals(scenarioGroups[index], scenarioGroupById[groupId])
            scenarioGroupById.getValue(groupId).options.forEach { label ->
                val option = EcgScenarioOptionId.fromLegacy(groupId, label)
                assertNotNull(option)
                assertEquals(groupId, option?.group)
            }
        }
    }
"""
    t = t.rsplit("}", 1)[0] + addition + "}\n"
    test.write_text(t, encoding="utf-8")

print("Scenario picker migrated to typed group/option identities; catalog mapping integrity test added.")
