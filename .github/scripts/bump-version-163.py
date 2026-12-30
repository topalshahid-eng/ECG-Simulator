from pathlib import Path
import os
p = Path(os.environ["PROJECT_ROOT"]) / "app/build.gradle.kts"
s = p.read_text(encoding="utf-8")
if 'versionCode = 272' in s and 'versionName = "1.1.162"' in s:
    s = s.replace('versionCode = 272', 'versionCode = 273', 1)
    s = s.replace('versionName = "1.1.162"', 'versionName = "1.1.163"', 1)
elif 'versionCode = 273' in s and 'versionName = "1.1.163"' in s:
    pass
else:
    raise SystemExit("Unexpected app version; refusing to overwrite")
p.write_text(s, encoding="utf-8")
print("Set app version to 1.1.163 (versionCode 273).")
