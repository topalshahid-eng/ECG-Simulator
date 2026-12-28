from pathlib import Path
import os

root = Path(os.environ["PROJECT_ROOT"])
ui = root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
s = ui.read_text(encoding="utf-8")

start_marker = "                BoxWithConstraints(Modifier.fillMaxWidth().onGloballyPositioned {"
end_marker = "\n                }\n                if (metricPickerExpanded)"
start = s.find(start_marker)
if start < 0:
    raise SystemExit("Metric row start not found")
end = s.find(end_marker, start)
if end < 0:
    raise SystemExit("Metric row end not found")
metric_block = s[start:end + len("\n                }")]
s = s[:start] + s[end + len("\n                }"):]

target = "\n                        }\n                        }\n                        LeadGrid(activeLeadSet"
if s.count(target) != 1:
    raise SystemExit(f"Lead controls insertion point expected once, found {s.count(target)}")
s = s.replace(
    target,
    "\n                        }\n" + metric_block + "\n                        }\n                        LeadGrid(activeLeadSet",
    1
)

old = 'Modifier.size(width = 34.dp, height = 34.dp)'
new = 'Modifier.size(width = if (LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE) 28.dp else 34.dp, height = if (LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE) 28.dp else 34.dp)'
if s.count(old) != 1:
    raise SystemExit(f"Toolbar gear size expected once, found {s.count(old)}")
s = s.replace(old, new, 1)

ui.write_text(s, encoding="utf-8")
print("Moved metric cards directly below the 12 / Right / Dorsal selector row and reduced landscape toolbar height.")
