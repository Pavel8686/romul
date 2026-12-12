"""V4.0: instruct-LLM на GGUF (Saiga-7B / Mistral-7B). Ленивая загрузка.
Путь к модели — абсолютный от корня проекта (не зависит от cwd).
"""
from pathlib import Path
import os

import os as _os
_USE_CLOUD = _os.getenv("ROMUL_USE_CLOUD", "0") == "1"
_CLOUD_URL = _os.getenv("ROMUL_CLOUD_URL", "http://localhost:11434/v1")
_CLOUD_KEY = _os.getenv("ROMUL_CLOUD_KEY", "ollama")
_CLOUD_MODEL = _os.getenv("ROMUL_CLOUD_MODEL", "qwen2.5-coder:32b")
_CLOUD_CLIENT = None

def _get_cloud_client():
    global _CLOUD_CLIENT
    if _CLOUD_CLIENT is None:
        from openai import OpenAI
        _CLOUD_CLIENT = OpenAI(base_url=_CLOUD_URL, api_key=_CLOUD_KEY)
    return _CLOUD_CLIENT

def _cloud_generate(prompt, max_tokens=500, temperature=0.0, stop=None):
    kwargs = {
        "model": _CLOUD_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    if stop:
        kwargs["stop"] = stop if isinstance(stop, list) else [stop]
    client = _get_cloud_client()
    resp = client.chat.completions.create(**kwargs)
    return resp.choices[0].message.content or ""

# V4.0.1: абсолютный путь от корня проекта (родитель scripts/), не от cwd.
_DEFAULT_GGUF = Path(__file__).resolve().parent.parent / "models" / "v4.0" / "Qwen2.5-7B-Instruct-Q4_K_M.gguf"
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
        n_ctx=8192,
        n_threads=n_threads,
        n_gpu_layers=0,
        verbose=False,
    )
    return _llm

def generate(prompt, max_tokens=256, temperature=0.7, top_p=0.9, stop=None):
    if _USE_CLOUD:
        return _cloud_generate(prompt, max_tokens=max_tokens,
                               temperature=temperature, stop=stop)
    """Прямая генерация: prompt -> текст. V4.2b: +stop (список строк)."""
    llm = _load()
    kwargs = dict(
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens,
        temperature=temperature,
        top_p=top_p,
    )
    if stop:
        kwargs["stop"] = stop
    out = llm.create_chat_completion(**kwargs)
    return out["choices"][0]["message"]["content"]

def generate_rag(question, chunks, max_tokens=300, temperature=0.3):
    """RAG-пересказ: LLM получает только фрагменты и вопрос."""
    if not chunks:
        return generate(question, max_tokens=max_tokens, temperature=temperature)
    ctx = "\n\n".join(f"[{i+1}] {c}" for i, c in enumerate(chunks[:5]))
    prompt = (
        "Ты — финансовый ассистент Romul. Ответь на вопрос, "
        "используя ТОЛЬКО фрагменты ниже. Пиши связно, 3–5 предложений, "
        "без воды. Если во фрагментах нет ответа — скажи «В предоставленных "
        "фрагментах ответа нет».\n\n"
        f"Вопрос: {question}\n\n"
        f"Фрагменты:\n{ctx}\n\nОтвет:"
    )
    return generate(prompt, max_tokens=max_tokens, temperature=temperature)

def is_available():
    """True, если GGUF загружается (без падения)."""
    try:
        _load()
        return True
    except Exception:
        return False
