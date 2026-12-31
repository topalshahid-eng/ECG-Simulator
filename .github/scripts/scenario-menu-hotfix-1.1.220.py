from pathlib import Path
import os

root = Path(os.environ.get("PROJECT_ROOT", "."))
picker = root / "app/src/main/java/com/example/ecgsimulator/ScenarioPicker.kt"
source = picker.read_text(encoding="utf-8")
source = source.replace("import androidx.compose.foundation.lazy.LazyColumn\n", "")
source = source.replace("import androidx.compose.foundation.lazy.items\n", "")

start = """                                // Compose only the visible menu rows. The previous forEach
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
                                }"""
replacement = """                                DropdownMenuItem(
                                    text = { Text(scenarioText(group.title, language), fontWeight = FontWeight.Bold, fontSize = 12.sp) },
                                    onClick = { expandedGroup = null },
                                    enabled = false
                                )
                                group.options.forEach { label ->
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
                                }"""
assert source.count(start) == 1, "Lazy menu block not found exactly once"
source = source.replace(start, replacement)
picker.write_text(source, encoding="utf-8")

gradle = root / "app/build.gradle.kts"
build = gradle.read_text(encoding="utf-8")
assert 'versionCode = 329' in build and 'versionName = "1.1.219"' in build
build = build.replace('versionCode = 329', 'versionCode = 330').replace('versionName = "1.1.219"', 'versionName = "1.1.220"')
gradle.write_text(build, encoding="utf-8")

(root / "RELEASE_NOTES_1.1.220.md").write_text("""# ECG Simulator 1.1.220

- Hotfix: reverted the nested LazyColumn inside Material3 DropdownMenu, which could crash when a scenario group was opened.
- Restored the supported DropdownMenuItem composition model.
- Retained the 1.1.218 isolated simulation-clock state optimization.
- Scenario catalogue, enable/disable rules, ECG models and layout are unchanged.
""", encoding="utf-8")
