# G:\Romul\scripts\_patch_llm_instruct_qwen.py
"""Фикс llm_instruct: _DEFAULT_GGUF → Qwen2.5-7B-Instruct-Q4_K_M.gguf."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "llm_instruct.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4202qwen"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

OLD = 'saiga-7b.Q4_K_M.gguf'
NEW = 'Qwen2.5-7B-Instruct-Q4_K_M.gguf'

if OLD not in text:
    print(f"НЕТ СОВПАДЕНИЙ: {OLD!r}")
    sys.exit(1)

cnt = text.count(OLD)
text = text.replace(OLD, NEW)
print(f"  {OLD!r} -> {NEW!r}  ({cnt} раз)")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: llm_instruct._DEFAULT_GGUF → Qwen2.5-7B-Instruct")