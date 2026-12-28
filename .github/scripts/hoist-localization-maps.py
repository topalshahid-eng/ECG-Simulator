from pathlib import Path
import os
import re

project_root = Path(os.environ["PROJECT_ROOT"])
path = project_root / "app/src/main/java/com/example/ecgsimulator/EcgUi.kt"
source = path.read_text(encoding="utf-8")


def extract_map(source: str, local_name: str, global_name: str):
    match = re.search(rf"(?m)^    val {re.escape(local_name)} = mapOf\(", source)
    if not match:
        raise SystemExit(f"Could not find local map: {local_name}")
    open_paren = source.find("(", match.start())
    depth = 0
    in_string = in_char = in_line_comment = in_block_comment = False
    escaped = False
    close = None
    i = open_paren
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if in_line_comment:
            if ch == "\n":
                in_line_comment = False
        elif in_block_comment:
            if ch == "*" and nxt == "/":
                in_block_comment = False
                i += 1
        elif in_string or in_char:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif (in_string and ch == '"') or (in_char and ch == "'"):
                in_string = in_char = False
        else:
            if ch == "/" and nxt == "/":
                in_line_comment = True
                i += 1
            elif ch == "/" and nxt == "*":
                in_block_comment = True
                i += 1
            elif ch == '"':
                in_string = True
            elif ch == "'":
                in_char = True
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    close = i
                    break
        i += 1
    if close is None:
        raise SystemExit(f"Unbalanced map expression: {local_name}")

    line_start = source.rfind("\n", 0, match.start()) + 1
    line_end = source.find("\n", close)
    if line_end < 0:
        line_end = len(source)
    block = source[line_start:line_end]
    block = re.sub(
        rf"^    val {re.escape(local_name)} =",
        f"private val {global_name} =",
        block,
        count=1,
    )
    updated = source[:line_start] + source[line_end + (1 if line_end < len(source) else 0):]
    return updated, block


hoisted = []
for local_name, global_name in (
    ("en", "EN_TRANSLATIONS"),
    ("az", "AZ_TRANSLATIONS"),
    ("ka", "KA_TRANSLATIONS"),
    ("translations", "TEACHING_TRANSLATIONS"),
):
    source, block = extract_map(source, local_name, global_name)
    hoisted.append(block)

for old, new in (
    ("en[s]", "EN_TRANSLATIONS[s]"),
    ("az[s]", "AZ_TRANSLATIONS[s]"),
    ("ka[s]", "KA_TRANSLATIONS[s]"),
    ("translations[value]", "TEACHING_TRANSLATIONS[value]"),
):
    source = source.replace(old, new)

anchor = "internal fun tr(s: String, lang: String): String {"
if anchor not in source:
    raise SystemExit("Translation function anchor not found")
source = source.replace(anchor, "\n\n".join(hoisted) + "\n\n" + anchor, 1)
path.write_text(source, encoding="utf-8")
print("Hoisted localization maps to immutable file-level values.")
