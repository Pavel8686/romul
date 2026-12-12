# G:\Romul\scripts\_patch_pretok_rugpt3_v2.py
"""Добавить pre-tokenizer hash rugpt3small в llama.cpp conversion/base.py (v2 — точный)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "tools", "llama.cpp", "conversion", "base.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.rugpt3v2"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Проверка: уже есть rugpt3?
if "6af7419" in text:
    print("SKIP: rugpt3 hash уже есть")
    sys.exit(0)

# Точный OLD — 12 пробелов + raise
OLD = '            raise NotImplementedError("BPE pre-tokenizer was not recognized - update get_vocab_base_pre()")'

NEW = '''            # V4.22.1: rugpt3small (Russian GPT-2 BPE)
            if chkhsh == "6af741926fc734a2f14336f72b696c7154611be519447976ff95930fdc0fa6f4":
                # ref: https://huggingface.co/ai-forever/rugpt3small_based_on_gpt2
                res = "gpt2"
                return res
            raise NotImplementedError("BPE pre-tokenizer was not recognized - update get_vocab_base_pre()")'''

if OLD not in text:
    print(f"НЕТ СОВПАДЕНИЙ (12 пробелов). Показать строки с raise NotImplementedError:")
    for i, line in enumerate(text.split("\n"), 1):
        if "NotImplementedError" in line and "pre-tokenizer" in line:
            print(f"  {i}: {line!r}")
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: rugpt3small pre-tokenizer hash добавлен")