from pathlib import Path
import os

p = Path(os.environ["PROJECT_ROOT"]) / "app/build.gradle.kts"
s = p.read_text(encoding="utf-8")
if 'versionCode = 277' in s and 'versionName = "1.1.167"' in s:
    s = s.replace('versionCode = 277', 'versionCode = 278', 1)
    s = s.replace('versionName = "1.1.167"', 'versionName = "1.1.168"', 1)
else:
    raise SystemExit("Unexpected app version; refusing to overwrite")
p.write_text(s, encoding="utf-8")
print("Set app version to 1.1.168 (versionCode 278).")
