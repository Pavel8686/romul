# G:\Romul\scripts\_patch_has_ollama_model_v2.py
"""_has_ollama_model: romul-finance/core_coding → файл GGUF (v2)."""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "core_v2.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4225v2"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Проверка: уже с файлом?
if 'core_finance_llama-bpe' in text and '_has_ollama_model' in text:
    print("SKIP: уже с файлом")
    sys.exit(0)

# Найти _has_ollama_model
idx = text.find("    def _has_ollama_model")
if idx == -1:
    print("ERROR: _has_ollama_model не найден")
    sys.exit(1)

# Показать текущий
m = re.search(r"(    def _has_ollama_model.*?)(?=\n    def |\Z)", text, re.DOTALL)
if not m:
    print("ERROR: блок не найден")
    sys.exit(2)

OLD = m.group(1)
print(f"=== _has_ollama_model: {len(OLD)} символов ===")
print(OLD[:500])

NEW = '''    def _has_ollama_model(self, name: str) -> bool:
        """V4.22.5: romul-finance / core_coding — файл GGUF (llama-cpp)."""
        if name == "romul-finance":
            gguf = Path(_ROOT) / "models" / "v4.21" / "core_finance_llama-bpe.gguf"
            if gguf.exists():
                return True
        if name == "core_coding":
            gguf = Path(_ROOT) / "models" / "v4.21" / "core_coding_llama-bpe.gguf"
            if gguf.exists():
                return True
        try:
            import requests
            r = requests.get("http://localhost:11434/api/tags", timeout=5)
            r.raise_for_status()
            models = [m.get("name", "") for m in r.json().get("models", [])]
            return any(name in m for m in models)
        except Exception:
            return False

'''

text = text[:m.start(1)] + NEW + text[m.end(1):]
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: _has_ollama_model — romul-finance + core_coding (файлы GGUF)")