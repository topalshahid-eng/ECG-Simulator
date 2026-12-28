from pathlib import Path
import os
import re

root = Path(os.environ["PROJECT_ROOT"])
ui = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
picker = root / "app/src/main/java/com/example/ecgsimulator/ScenarioPicker.kt"

p = picker.read_text(encoding="utf-8")
pattern = r'\n        Text\(\n            "\$\{scenarioText\("Текущая комбинация".*?\n        \)\n        scenarioGroups'
p2, count = re.subn(pattern, "\n        scenarioGroups", p, count=1, flags=re.S)
if count != 1:
    raise SystemExit(f"Current combination label in ScenarioPicker not found exactly once (found {count})")
picker.write_text(p2, encoding="utf-8")

s = ui.read_text(encoding="utf-8")
call_old = "                    rhythm = settings.rhythm,"
call_new = "                    scenarioSummary = scenarioSummaryText(scenarioSelections(settings), language),"
if s.count(call_old) != 1:
    raise SystemExit(f"MonitorTopBar rhythm argument expected once, found {s.count(call_old)}")
s = s.replace(call_old, call_new, 1)

sig_old = "    rhythm: String,"
sig_new = "    scenarioSummary: String,"
if s.count(sig_old) != 1:
    raise SystemExit(f"MonitorTopBar rhythm parameter expected once, found {s.count(sig_old)}")
s = s.replace(sig_old, sig_new, 1)

text_old = '            Text(tr(rhythm, language), color = Color(0xFF9DB4C4), fontSize = 10.sp, fontWeight = FontWeight.SemiBold, maxLines = 1)'
text_new = '            Text(scenarioSummary, color = Color(0xFF9DB4C4), fontSize = 9.sp, fontWeight = FontWeight.SemiBold, maxLines = 2)'
if s.count(text_old) != 1:
    raise SystemExit(f"Sinus/rhythm subtitle expected once, found {s.count(text_old)}")
s = s.replace(text_old, text_new, 1)

helper = r'''
internal fun scenarioSummaryText(selected: List<String>, language: String): String {
    val shortTitles = listOf("Ритм", "Провод.", "ЭОС", "Морф.", "Электр.", "Стим.")
    val details = selected.mapIndexedNotNull { index, value ->
        value.takeIf {
            it.isNotBlank() && it !in setOf(
                "Без блокады", "Без дополнительных изменений",
                "Без электролитных изменений", "Без стимуляции"
            )
        }?.let { "${tr(shortTitles[index], language)}: ${tr(it.removeSuffix("*"), language)}" }
    }.joinToString(" · ").ifBlank { tr("Базовый синусовый ритм", language) }
    return "${tr("Текущая комбинация", language)}: $details"
}

'''
anchor = "@Composable\ninternal fun MonitorTopBar("
if s.count(anchor) != 1:
    raise SystemExit("MonitorTopBar declaration anchor not found exactly once")
s = s.replace(anchor, helper + anchor, 1)
ui.write_text(s, encoding="utf-8")
print("Moved the current rhythm-combination summary into the first toolbar row and removed the old Sinus rhythm subtitle.")
