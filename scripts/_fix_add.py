import ast
from pathlib import Path

UM = Path("scripts/unknown_memory.py")
src = UM.read_text(encoding="utf-8")

old = """        with open(self.path / f"{mem_id}.json", "w", encoding="utf-8") as f:
            json.dump(record, f, ensure_ascii=False, indent=2)"""
new = """        # V3.28: писать в level_1 (list_all читает только level_*/)
        level1 = self.path / "level_1"
        level1.mkdir(parents=True, exist_ok=True)
        with open(level1 / f"{mem_id}.json", "w", encoding="utf-8") as f:
            json.dump(record, f, ensure_ascii=False, indent=2)"""

if old not in src:
    print("OLD NOT FOUND")
    raise SystemExit(1)

src = src.replace(old, new, 1)
UM.with_suffix(".py.bak_before_v328").write_text(src, encoding="utf-8")
UM.write_text(src, encoding="utf-8")
ast.parse(src)
print("unknown_memory.py SYNTAX OK")
