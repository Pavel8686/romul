"""V4.0: валидация GGUF — загрузка + генерация 10 токенов."""
import sys
from pathlib import Path
from llama_cpp import Llama

def main(path):
    p = Path(path)
    if not p.exists():
        print(f"FAIL: {p} не существует")
        return 1
    print(f"File: {p} ({p.stat().st_size/1e9:.2f} GB)")
    print("Загрузка (может занять 30-90 сек, mmap)...")
    llm = Llama(
        model_path=str(p),
        n_ctx=512,
        n_threads=4,
        n_gpu_layers=0,
        verbose=False,
    )
    print("Загружено. Генерация...")
    out = llm.create_chat_completion(
        messages=[{"role": "user", "content": "Скажи одно слово: привет"}],
        max_tokens=10, temperature=0.0,
    )
    text = out["choices"][0]["message"]["content"]
    print(f"Ответ: {text!r}")
    if len(text.strip()) == 0:
        print("FAIL: пустой ответ")
        return 1
    print("OK: GGUF валиден")
    return 0

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "models/v4.0/saiga-7b.Q4_K_M.gguf"
    sys.exit(main(path))