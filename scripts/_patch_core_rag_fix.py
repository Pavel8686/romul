# G:\Romul\scripts\_patch_core_rag_fix.py
"""Core.think: RAG.answer(question) без use_llm (RAG по умолчанию extract)."""
import os, sys, inspect
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "core_v2.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4216r"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

OLD = '                result = self.rag.answer(question, use_llm=False)'
NEW = '                result = self.rag.answer(question)'

if OLD not in text:
    print(f"НЕТ СОВПАДЕНИЙ: {OLD!r}")
    # Показать строки с rag.answer
    for line in text.split("\n"):
        if "rag.answer" in line:
            print(f"  {line!r}")
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: RAG.answer(question) без use_llm")