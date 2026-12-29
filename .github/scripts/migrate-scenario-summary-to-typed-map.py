from pathlib import Path
import os
root = Path(os.environ['PROJECT_ROOT'])
path = root / 'app/src/main/java/com/example/ecgsimulator/EcgUi.kt'
source = path.read_text(encoding='utf-8')
old = '''scenarioSummary = "Текущая комбинация: " + scenarioSelections(settings).mapIndexedNotNull { index, value ->
                        value.takeIf { it.isNotBlank() && it !in setOf("Без блокады", "Без дополнительных изменений", "Без электролитных изменений", "Без стимуляции") }
                            ?.let { "${listOf("Ритм", "Провод.", "ЭОС", "Морф.", "Электр.", "Стим.")[index]}: ${it.removeSuffix("*")}" }
                    }.joinToString(" · "),'''
new = '''scenarioSummary = "Текущая комбинация: " + settings.selectedScenarioOptionIdsByGroup().mapNotNull { (group, option) ->
                        val value = option.legacyLabel
                        value.takeIf { it.isNotBlank() && it !in setOf("Без блокады", "Без дополнительных изменений", "Без электролитных изменений", "Без стимуляции") }
                            ?.let {
                                val title = when (group) {
                                    EcgScenarioGroupId.RHYTHM -> "Ритм"
                                    EcgScenarioGroupId.CONDUCTION -> "Провод."
                                    EcgScenarioGroupId.AXIS -> "ЭОС"
                                    EcgScenarioGroupId.MORPHOLOGY -> "Морф."
                                    EcgScenarioGroupId.ELECTROLYTE -> "Электр."
                                    EcgScenarioGroupId.PACING -> "Стим."
                                }
                                "$title: ${it.removeSuffix("*")}"
                            }
                    }.joinToString(" · "),'''
if new in source:
    print("already applied")
elif old not in source:
    raise SystemExit("Expected legacy scenario summary block not found; refusing unsafe patch")
else:
    path.write_text(source.replace(old, new, 1), encoding='utf-8')
    print("Migrated scenario summary to typed group map")
