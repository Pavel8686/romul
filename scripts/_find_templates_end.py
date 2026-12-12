from pathlib import Path
s = Path("scripts/code_generator.py").read_text(encoding="utf-8")
start = s.find("TEMPLATES = {")
depth = 0
end = -1
in_str = None
i = start
while i < len(s):
    c = s[i]
    # пропускать строки
    if in_str:
        if c == "\\":
            i += 2
            continue
        if c == in_str:
            in_str = None
        i += 1
        continue
    if c in ("'", '"'):
        in_str = c
        i += 1
        continue
    if c == "{":
        depth += 1
    elif c == "}":
        depth -= 1
        if depth == 0:
            end = i
            break
    i += 1
print(f"TEMPLATES: {start}..{end}")
print(s[end-100:end+100])
