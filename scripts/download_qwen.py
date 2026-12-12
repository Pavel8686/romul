"""V4.0.3: скачать Qwen2.5-7B-Instruct Q4_K_M (GGUF, ~4.5 GB).
Фолбэки: Qwen/Qwen2.5-7B-Instruct-GGUF → bartowski → lmstudio-community.
"""
import sys
from pathlib import Path
from huggingface_hub import hf_hub_download

CANDIDATES = [
    ("Qwen/Qwen2.5-7B-Instruct-GGUF", "qwen2.5-7b-instruct-q4_k_m.gguf"),
    ("bartowski/Qwen2.5-7B-Instruct-GGUF", "Qwen2.5-7B-Instruct-Q4_K_M.gguf"),
    ("lmstudio-community/Qwen2.5-7B-Instruct-GGUF", "Qwen2.5-7B-Instruct-Q4_K_M.gguf"),
]

OUT_DIR = Path("models/v4.0")
OUT_DIR.mkdir(parents=True, exist_ok=True)

def try_download(repo_id, filename):
    print(f"\n=== Попытка: {repo_id}/{filename} ===")
    try:
        p = hf_hub_download(
            repo_id=repo_id,
            filename=filename,
            local_dir=str(OUT_DIR),
            local_dir_use_symlinks=False,
        )
        size = Path(p).stat().st_size / 1e9
        print(f"OK: {p} ({size:.2f} GB)")
        return Path(p)
    except Exception as e:
        print(f"FAIL: {type(e).__name__}: {e}")
        return None

def main():
    for repo_id, filename in CANDIDATES:
        p = try_download(repo_id, filename)
        if p:
            print(f"\n>>> Успех. Модель: {p}")
            print(f">>> Обнови _DEFAULT_GGUF в llm_instruct.py на этот путь.")
            return 0
    print("\n>>> Все попытки провалились. См. логи выше.")
    return 1

if __name__ == "__main__":
    sys.exit(main())