# G:\Romul\scripts\_patch_core_think_coding_qwen.py
"""Core.think: coding → Qwen 32B (не core_coding — quality rugpt3small плохое)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "core_v2.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4222think_qwen"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

OLD = '''        # V4.22.1-2: выбор модели — finance/coding, иначе Qwen 32B
        chosen_model = OLLAMA_MODEL
        if category == "finance" and self._has_ollama_model("romul-finance"):
            chosen_model = "romul-finance"
        elif category == "coding":
            gguf = Path(_ROOT) / "models" / "v4.21" / "core_coding_llama-bpe.gguf"
            if gguf.exists():
                chosen_model = "core_coding"'''

NEW = '''        # V4.22.2b: coding → Qwen 32B (rugpt3small quality плохое)
        # core_coding отключён до v4.22.3 (EWC на Qwen 32B)
        chosen_model = OLLAMA_MODEL
        if category == "finance" and self._has_ollama_model("romul-finance"):
            chosen_model = "romul-finance"'''

if OLD not in text:
    print("НЕТ СОВПАДЕНИЙ — блок выбора модели не найден")
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: think — coding → Qwen 32B (core_coding отключён)")