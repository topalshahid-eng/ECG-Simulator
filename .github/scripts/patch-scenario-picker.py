from pathlib import Path
import os
root=Path(os.environ["PROJECT_ROOT"])
p=root / "app/src/main/java/com/example/ecgsimulator/ScenarioPicker.kt"
s=p.read_text(encoding="utf-8")
for imp in (
    "import androidx.compose.foundation.layout.Box",
    "import androidx.compose.material3.DropdownMenu",
    "import androidx.compose.material3.DropdownMenuItem",
    "import androidx.compose.ui.text.font.FontWeight",
):
    if imp not in s:
        s=s.replace("import androidx.compose.foundation.layout.Arrangement\\n", "import androidx.compose.foundation.layout.Arrangement\\n"+imp+"\\n", 1) if "foundation.layout.Box" in imp else s
        if "foundation.layout.Box" not in imp:
            s=s.replace("import androidx.compose.material3.AssistChip\\n", "import androidx.compose.material3.AssistChip\\n"+imp+"\\n", 1) if "material3." in imp else s
            if "ui.text.font" in imp:
                s=s.replace("import androidx.compose.ui.graphics.Color\\n", "import androidx.compose.ui.graphics.Color\\n"+imp+"\\n", 1)
start=s.index("@Composable\ninternal fun ScenarioPicker(")
end=s.index("\ninternal fun scenarioSelections(", start)
new=r'''@Composable
internal fun ScenarioPicker(
    selected: List<String>,
    language: String,
    onSelect: (Int, String) -> Unit
) {
    var expandedGroup by remember { mutableStateOf<Int?>(null) }
    val dominant = selected.indexOfFirst { scenarioIsDominant(it) }
    val priority = listOf(0, 1, 3, 4, 5, 2)
    val shortTitles = listOf("Ритм", "Проводимость", "ЭОС", "Морфология", "Электролиты", "Стимуляция")
    Column(verticalArrangement = Arrangement.spacedBy(5.dp), modifier = Modifier.fillMaxWidth()) {
        Text(
            "${scenarioText("Текущая комбинация", language)}: " +
                selected.mapIndexedNotNull { i, value ->
                    value.takeIf {
                        it.isNotBlank() && it !in setOf(
                            "Без блокады", "Без дополнительных изменений",
                            "Без электролитных изменений", "Без стимуляции"
                        )
                    }?.let { "${scenarioText(shortTitles[i], language)}: ${scenarioText(it.removeSuffix("*"), language)}" }
                }.joinToString(" · ").ifBlank { "Базовый синусовый ритм" },
            color = Color(0xFF72E8D0), fontSize = 10.sp, maxLines = 2
        )
        scenarioGroups.indices.toList().chunked(3).forEach { rowGroups ->
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                rowGroups.forEach { index ->
                    val group = scenarioGroups[index]
                    val overridingIndex = if (dominant >= 0 && dominant != index &&
                        scenarioConflict(selected[dominant], dominant, selected[index], index)) {
                        dominant
                    } else {
                        priority.takeWhile { it != index }.firstOrNull { higher ->
                            val highDefault = when (higher) {
                                0 -> "Синусовый ритм"
                                1 -> "Без блокады"
                                2 -> "Нормальная ЭОС"
                                3 -> "Без дополнительных изменений"
                                4 -> "Без электролитных изменений"
                                else -> "Без стимуляции"
                            }
                            selected[higher] != highDefault &&
                                scenarioConflict(selected[higher], higher, selected[index], index)
                        }
                    }
                    val overridden = overridingIndex != null
                    val conflicts = selected.mapIndexedNotNull { other, value ->
                        if (other != index && scenarioConflict(selected[index], index, value, other)) value.removeSuffix("*") else null
                    }
                    Column(Modifier.weight(1f)) {
                        Box {
                            AssistChip(
                                onClick = { expandedGroup = if (expandedGroup == index) null else index },
                                modifier = Modifier.fillMaxWidth(),
                                label = {
                                    Column {
                                        Text(scenarioText(shortTitles[index], language), fontSize = 10.sp, maxLines = 1)
                                        Text(
                                            scenarioText(selected[index].removeSuffix("*"), language),
                                            fontSize = 8.sp, maxLines = 1, color = Color(0xFF72E8D0)
                                        )
                                    }
                                },
                                colors = AssistChipDefaults.assistChipColors(
                                    labelColor = if (overridden) Color.Gray else Color.White
                                )
                            )
                            DropdownMenu(
                                expanded = expandedGroup == index,
                                onDismissRequest = { expandedGroup = null },
                                modifier = Modifier.heightIn(max = 360.dp)
                            ) {
                                DropdownMenuItem(
                                    text = { Text(scenarioText(group.title, language), fontWeight = FontWeight.Bold, fontSize = 12.sp) },
                                    onClick = { expandedGroup = null },
                                    enabled = false
                                )
                                group.options.forEach { option ->
                                    val conflict = selected.mapIndexedNotNull { other, value ->
                                        if (other != index && scenarioConflict(option, index, value, other)) value else null
                                    }.isNotEmpty()
                                    val disabled = overridden || (conflict && !scenarioIsDominant(option))
                                    DropdownMenuItem(
                                        text = {
                                            Text(
                                                scenarioText(option.removeSuffix("*"), language) +
                                                    if (scenarioIsDominant(option)) " *" else "",
                                                fontSize = 11.sp,
                                                color = if (selected[index] == option) Color(0xFF55E6C1) else Color.Unspecified
                                            )
                                        },
                                        onClick = {
                                            onSelect(index, option)
                                            expandedGroup = null
                                        },
                                        enabled = !disabled
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }
        Text(
            scenarioText("Учебная модель: отдельные варианты без специализированной формы сигнала отображаются упрощённо и не предназначены для клинической диагностики.", language),
            color = Color.LightGray, fontSize = 9.sp
        )
    }
}
'''
s=s[:start]+new+s[end:]
p.write_text(s,encoding="utf-8")
print("Replaced ScenarioPicker with six compact popup category buttons.")
