from pathlib import Path
import os

root = Path(os.environ.get("PROJECT_ROOT", "."))
picker = root / "app/src/main/java/com/example/ecgsimulator/ScenarioPicker.kt"
source = picker.read_text(encoding="utf-8")

imports = "import androidx.compose.foundation.lazy.LazyColumn\nimport androidx.compose.foundation.lazy.items\n"
assert "import androidx.compose.foundation.lazy.LazyColumn" not in source
anchor = "import androidx.compose.foundation.layout.*\n"
assert source.count(anchor) == 1
source = source.replace(anchor, anchor + imports)

old = """                            DropdownMenu(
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
                                    val implemented = scenarioOptionHasWaveformSupport(option)
                                    val disabled = !scenarioOptionIsEnabled(option, selected)
                                    DropdownMenuItem(
                                        text = {
                                            Text(
                                                scenarioText(label.removeSuffix("*"), language) +
                                                    (if (scenarioIsDominant(option)) " *" else "") +
                                                    (if (!implemented) " · нет модели" else ""),
                                                fontSize = 11.sp,
                                                color = if (current == option) Color(0xFF55E6C1) else Color.Unspecified
                                            )
                                        },
                                        onClick = { option?.let(onSelect); expandedGroup = null },
                                        enabled = !disabled
                                    )
                                }
                            }"""
new = """                            DropdownMenu(
                                expanded = expandedGroup == groupId,
                                onDismissRequest = { expandedGroup = null },
                                modifier = Modifier.heightIn(max = 360.dp)
                            ) {
                                // Compose only the visible menu rows. The previous forEach
                                // eagerly composed every option in a group on popup open.
                                LazyColumn(
                                    modifier = Modifier
                                        .widthIn(min = 220.dp, max = 280.dp)
                                        .heightIn(max = 360.dp)
                                ) {
                                    item(key = "header-${groupId.name}") {
                                        DropdownMenuItem(
                                            text = { Text(scenarioText(group.title, language), fontWeight = FontWeight.Bold, fontSize = 12.sp) },
                                            onClick = { expandedGroup = null },
                                            enabled = false
                                        )
                                    }
                                    items(group.options, key = { label -> "${groupId.name}:$label" }) { label ->
                                        val option = EcgScenarioOptionId.fromLegacy(groupId, label)
                                        val implemented = scenarioOptionHasWaveformSupport(option)
                                        val disabled = !scenarioOptionIsEnabled(option, selected)
                                        DropdownMenuItem(
                                            text = {
                                                Text(
                                                    scenarioText(label.removeSuffix("*"), language) +
                                                        (if (scenarioIsDominant(option)) " *" else "") +
                                                        (if (!implemented) " · нет модели" else ""),
                                                    fontSize = 11.sp,
                                                    color = if (current == option) Color(0xFF55E6C1) else Color.Unspecified
                                                )
                                            },
                                            onClick = { option?.let(onSelect); expandedGroup = null },
                                            enabled = !disabled
                                        )
                                    }
                                }
                            }"""
assert source.count(old) == 1, "ScenarioPicker menu block did not match exactly"
source = source.replace(old, new)
picker.write_text(source, encoding="utf-8")

gradle = root / "app/build.gradle.kts"
build = gradle.read_text(encoding="utf-8")
assert 'versionCode = 328' in build and 'versionName = "1.1.218"' in build
build = build.replace('versionCode = 328', 'versionCode = 329').replace('versionName = "1.1.218"', 'versionName = "1.1.219"')
gradle.write_text(build, encoding="utf-8")

notes = root / "RELEASE_NOTES_1.1.219.md"
notes.write_text("""# ECG Simulator 1.1.219

- Scenario dropdowns now use a lazy list: only visible options are composed while scrolling.
- Removed an unused per-option conflict calculation from scenario menu composition.
- Scenario availability, conflict rules, selection behavior, labels, ECG models and layout remain unchanged.
""", encoding="utf-8")
