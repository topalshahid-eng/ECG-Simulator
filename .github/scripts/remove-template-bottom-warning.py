from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
target = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
source = target.read_text(encoding="utf-8")
line = '                    Text(tr("Распределение признаков упрощено; шаблон не является диагностическим заключением.", language), color = Color.LightGray, fontSize = 11.sp)\n'
if line not in source:
    raise SystemExit("Expected bottom warning in educational template dialog was not found; refusing to modify another element.")
target.write_text(source.replace(line, "", 1), encoding="utf-8")
print("Removed the warning caption from the bottom of the educational template dialog.")
