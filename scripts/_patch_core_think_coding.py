# G:\Romul\scripts\_patch_core_think_coding.py
"""Core.think: category == 'coding' → core_coding (если файл GGUF есть)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "core_v2.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4222think"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

OLD = '''        # V4.22.1: выбор модели — core_finance → romul-finance, иначе Qwen 32B
        chosen_model = OLLAMA_MODEL
        if category == "finance" and self._has_ollama_model("romul-finance"):
            chosen_model = "romul-finance"'''

NEW = '''        # V4.22.1-2: выбор модели — finance/coding, иначе Qwen 32B
        chosen_model = OLLAMA_MODEL
        if category == "finance" and self._has_ollama_model("romul-finance"):
            chosen_model = "romul-finance"
        elif category == "coding":
            gguf = Path(_ROOT) / "models" / "v4.21" / "core_coding_llama-bpe.gguf"
            if gguf.exists():
                chosen_model = "core_coding"'''

if OLD not in text:
    print("НЕТ СОВПАДЕНИЙ — блок выбора модели не найден")
    # Показать блок think
    import re
    m = re.search(r"# V4\.22.*?chosen_model = OLLAMA_MODEL.*?(?=\n        answer)", text, re.DOTALL)
    if m:
        print("=== Найден блок выбора модели ===")
        print(repr(m.group(0)[:500]))
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: think — coding → core_coding")