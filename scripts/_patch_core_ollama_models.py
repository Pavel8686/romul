# G:\Romul\scripts\_patch_core_ollama_models.py
"""Core: _llm(model=...) + think: finance → romul-finance, иначе Qwen 32B."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "core_v2.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4221"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# FIX1: _llm(model=None)
OLD1 = '''    def _llm(self, prompt: str, temperature: float = 0.3,
             max_tokens: int = 512, stop: Optional[list[str]] = None) -> str:
        try:
            import requests
            r = requests.post(
                OLLAMA_URL,
                json={
                    "model": OLLAMA_MODEL,'''

NEW1 = '''    def _llm(self, prompt: str, temperature: float = 0.3,
             max_tokens: int = 512, stop: Optional[list[str]] = None,
             model: Optional[str] = None) -> str:
        try:
            import requests
            model_name = model or OLLAMA_MODEL
            r = requests.post(
                OLLAMA_URL,
                json={
                    "model": model_name,'''

if OLD1 in text:
    text = text.replace(OLD1, NEW1, 1)
    print("  FIX1: _llm(model=...)")
else:
    print("  WARN1: _llm не найден")

# FIX2: think — выбор модели
OLD2 = '        answer = self._llm(prompt, temperature=0.3, max_tokens=max_tokens)'
NEW2 = '''        # V4.22.1: выбор модели — core_finance → romul-finance, иначе Qwen 32B
        chosen_model = OLLAMA_MODEL
        if category == "finance" and self._has_ollama_model("romul-finance"):
            chosen_model = "romul-finance"
        answer = self._llm(prompt, temperature=0.3, max_tokens=max_tokens, model=chosen_model)'''

if OLD2 in text:
    text = text.replace(OLD2, NEW2, 1)
    print("  FIX2: think — выбор модели")
else:
    print("  WARN2: think answer не найден")

# FIX3: _has_ollama_model
OLD3 = '''    # =========================================================
    # Адаптеры (временные LoRA)
    # ========================================================='''
NEW3 = '''    def _has_ollama_model(self, name: str) -> bool:
        """Проверить, есть ли модель в Ollama."""
        try:
            import requests
            r = requests.get("http://localhost:11434/api/tags", timeout=5)
            r.raise_for_status()
            models = [m.get("name", "") for m in r.json().get("models", [])]
            return any(name in m for m in models)
        except Exception:
            return False

    # =========================================================
    # Адаптеры (временные LoRA)
    # ========================================================='''
if OLD3 in text:
    text = text.replace(OLD3, NEW3, 1)
    print("  FIX3: _has_ollama_model")
else:
    print("  WARN3: Адаптеры anchor не найден")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: Core — Ollama model choice (finance → romul-finance)")