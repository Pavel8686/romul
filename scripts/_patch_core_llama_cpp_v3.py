# G:\Romul\scripts\_patch_core_llama_cpp_v3.py
"""Core._llm: romul-finance → llama-cpp-python (v3 — anchor model_name)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "core_v2.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4221lcpp3"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

if "from llama_cpp import Llama" in text:
    print("SKIP: llama-cpp уже есть")
    sys.exit(0)

# Anchor: model_name = model or OLLAMA_MODEL
ANCHOR = "model_name = model or OLLAMA_MODEL"
if ANCHOR not in text:
    print(f"НЕТ '{ANCHOR}' — _llm не найден?")
    sys.exit(1)

LLAMA_CPP_BLOCK = '''model_name = model or OLLAMA_MODEL
            # V4.22.1: romul-finance — llama-cpp-python (Ollama не знает gpt2 pre-tokenizer)
            if model_name == "romul-finance":
                try:
                    from llama_cpp import Llama
                    gguf_path = str(Path(_ROOT) / "models" / "v4.21" / "core_finance_llama-bpe.gguf")
                    if not Path(gguf_path).exists():
                        gguf_path = str(Path(_ROOT) / "models" / "v4.21" / "core_finance.gguf")
                    llm = Llama(model_path=gguf_path, n_ctx=2048, verbose=False)
                    out = llm(prompt, max_tokens=max_tokens, temperature=temperature,
                              top_p=0.9, repeat_penalty=1.5, frequency_penalty=0.5)
                    return out["choices"][0]["text"].strip()
                except Exception as e:
                    print(f"[Core] llama-cpp error: {e}")
                    model_name = OLLAMA_MODEL'''

# Заменить ПЕРВОЕ вхождение (в _llm)
idx = text.find(ANCHOR)
if idx == -1:
    print("НЕТ anchor")
    sys.exit(2)

text = text[:idx] + LLAMA_CPP_BLOCK + text[idx + len(ANCHOR):]

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: llama-cpp вставлен после model_name")