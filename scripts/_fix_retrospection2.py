import ast
from pathlib import Path

RP = Path("scripts/retrospection.py")
src = RP.read_text(encoding="utf-8")

# 1. Порог 0.5 -> 0.3
old1 = "def __init__(self, root=None, similarity_threshold=0.5, min_retries=3):"
new1 = "def __init__(self, root=None, similarity_threshold=0.3, min_retries=3):"
if old1 in src:
    src = src.replace(old1, new1, 1)
    print("threshold: 0.5 -> 0.3")

# 2. Пропускать smalltalk/команды/мусор
old2 = """            # V3.28: задачи кодинга — не для RAG, а для CodeGenerator
            content = rec.get("content", "")
            if "Task:" in content and "Error: code generation failed" in content:
                continue"""
new2 = """            # V3.28: задачи кодинга — не для RAG, а для CodeGenerator
            content = rec.get("content", "")
            if "Task:" in content and "Error: code generation failed" in content:
                continue
            # V3.28: smalltalk / команды / мусор — не решать
            content_lower = content.lower().strip()
            SKIP_PATTERNS = [
                "привет", "как дела", "hello", "hi ",
                "version", "ls ", "python -c", "\\\\",
            ]
            if any(p in content_lower for p in SKIP_PATTERNS):
                continue
            if len(content_lower) < 5:
                continue"""
if old2 in src:
    src = src.replace(old2, new2, 1)
    print("skip smalltalk/commands/junk")
else:
    print("WARNING: old2 not found, skip not added")

RP.with_suffix(".py.bak_before_v328b").write_text(src, encoding="utf-8")
RP.write_text(src, encoding="utf-8")
ast.parse(src)
print("retrospection.py SYNTAX OK")
