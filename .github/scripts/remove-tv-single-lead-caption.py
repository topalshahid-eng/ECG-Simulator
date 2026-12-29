from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
target = root / "app/src/main/java/com/example/ecgsimulator/TvDisplayController.kt"
source = target.read_text(encoding="utf-8")

old = '        Text(\n            "${tr("Отведение", content.language)} $selectedLead",'
new = '        Text(\n            selectedLead,'

if source.count(old) != 1:
    raise SystemExit(
        "Expected exactly one single-lead TV caption; refusing an unsafe replacement."
    )

updated = source.replace(old, new, 1)
if 'selectedLead,\n            color =' not in updated:
    raise SystemExit("TV lead label replacement did not preserve the label styling block.")

target.write_text(updated, encoding="utf-8")
print("TV single-lead screen now displays only the lead identifier.")
