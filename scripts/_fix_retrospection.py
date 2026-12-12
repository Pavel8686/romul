import ast
from pathlib import Path

RP = Path("scripts/retrospection.py")
src = RP.read_text(encoding="utf-8")

# Найти `for rec in pending:` в analyze_all
old = """        for rec in pending:
            # Защита от бесконечных попыток
            if rec["retries"] >= self.min_retries:
                self.unknown.mark_discard(rec["id"], "исчерпаны попытки")
                discarded += 1
                continue"""
new = """        for rec in pending:
            # V3.28: задачи кодинга — не для RAG, а для CodeGenerator
            content = rec.get("content", "")
            if "Task:" in content and "Error: code generation failed" in content:
                continue
            # Защита от бесконечных попыток
            if rec["retries"] >= self.min_retries:
                self.unknown.mark_discard(rec["id"], "исчерпаны попытки")
                discarded += 1
                continue"""

if old not in src:
    print("OLD NOT FOUND — попробуем другой вариант")
    # Fallback: вставить после `for rec in pending:`
    old2 = "        for rec in pending:\n"
    new2 = """        for rec in pending:
            # V3.28: задачи кодинга — не для RAG, а для CodeGenerator
            content = rec.get("content", "")
            if "Task:" in content and "Error: code generation failed" in content:
                continue
"""
    if old2 not in src:
        print("FAIL: for rec in pending not found")
        raise SystemExit(1)
    src = src.replace(old2, new2, 1)
else:
    src = src.replace(old, new, 1)

RP.with_suffix(".py.bak_before_v328").write_text(src, encoding="utf-8")
RP.write_text(src, encoding="utf-8")
ast.parse(src)
print("retrospection.py SYNTAX OK")
