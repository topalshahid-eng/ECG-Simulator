from pathlib import Path
import os

p = Path(os.environ["PROJECT_ROOT"]) / "app/build.gradle.kts"
s = p.read_text(encoding="utf-8")
if 'versionCode = 276' in s and 'versionName = "1.1.166"' in s:
    s = s.replace('versionCode = 276', 'versionCode = 277', 1)
    s = s.replace('versionName = "1.1.166"', 'versionName = "1.1.167"', 1)
else:
    raise SystemExit("Unexpected app version; refusing to overwrite")
p.write_text(s, encoding="utf-8")
print("Set app version to 1.1.167 (versionCode 277).")
