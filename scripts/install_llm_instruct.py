"""V4.0.1: установка правильной версии scripts/llm_instruct.py.
Перезаписывает файл на полную версию с _MODEL_PATH, is_available, generate_rag.
Бэкап: scripts/llm_instruct.py.bak.v4
"""
import shutil
from pathlib import Path

TARGET = Path("scripts/llm_instruct.py")
BAK = Path("scripts/llm_instruct.py.bak.v4")

CONTENT = '''"""V4.0: instruct-LLM на GGUF (Saiga-7B / Mistral-7B). Ленивая загрузка.
Путь к модели — абсолютный от корня проекта (не зависит от cwd).
"""
from pathlib import Path
import os

# V4.0.1: абсолютный путь от корня проекта (родитель scripts/), не от cwd.
_DEFAULT_GGUF = Path(__file__).resolve().parent.parent / "models" / "v4.0" / "saiga-7b.Q4_K_M.gguf"
_MODEL_PATH = os.environ.get("ROMUL_GGUF", str(_DEFAULT_GGUF))

_llm = None

def _load():
    global _llm
    if _llm is not None:
        return _llm
    from llama_cpp import Llama
    p = Path(_MODEL_PATH)
    if not p.exists():
        raise FileNotFoundError(
            f"GGUF не найден: {p}. Скачай через scripts/download_saiga.py "
            f"или задай ROMUL_GGUF=<path>."
        )
    n_threads = max(1, (os.cpu_count() or 4) // 2)
    _llm = Llama(
        model_path=str(p),
        n_ctx=2048,
        n_threads=n_threads,
        n_gpu_layers=0,
        verbose=False,
    )
    return _llm

def generate(prompt, max_tokens=256, temperature=0.7, top_p=0.9):
    """Прямая генерация: prompt -> текст."""
    llm = _load()
    out = llm.create_chat_completion(
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens,
        temperature=temperature,
        top_p=top_p,
    )
    return out["choices"][0]["message"]["content"]

def generate_rag(question, chunks, max_tokens=300, temperature=0.3):
    """RAG-пересказ: LLM получает только фрагменты и вопрос."""
    if not chunks:
        return generate(question, max_tokens=max_tokens, temperature=temperature)
    ctx = "\\n\\n".join(f"[{i+1}] {c}" for i, c in enumerate(chunks[:5]))
    prompt = (
        "Ты — финансовый ассистент Romul. Ответь на вопрос, "
        "используя ТОЛЬКО фрагменты ниже. Пиши связно, 3–5 предложений, "
        "без воды. Если во фрагментах нет ответа — скажи «В предоставленных "
        "фрагментах ответа нет».\\n\\n"
        f"Вопрос: {question}\\n\\n"
        f"Фрагменты:\\n{ctx}\\n\\nОтвет:"
    )
    return generate(prompt, max_tokens=max_tokens, temperature=temperature)

def is_available():
    """True, если GGUF загружается (без падения)."""
    try:
        _load()
        return True
    except Exception:
        return False
'''

def main():
    if TARGET.exists() and not BAK.exists():
        shutil.copy2(TARGET, BAK)
        print(f"Бэкап: {BAK}")
    TARGET.write_text(CONTENT, encoding="utf-8")
    print(f"OK: {TARGET} записан ({len(CONTENT)} B)")
    print("\nПроверка: python .\\scripts\\check_gguf_path.py")

if __name__ == "__main__":
    main()