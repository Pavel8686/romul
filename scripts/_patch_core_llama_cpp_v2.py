# G:\Romul\scripts\_patch_core_llama_cpp_v2.py
"""Core._llm: romul-finance → llama-cpp-python с repeat_penalty."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "core_v2.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4221lcpp2"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

OLD = '''        if model_name == "romul-finance":
            try:
                from llama_cpp import Llama
                gguf_path = str(Path(_ROOT) / "models" / "v4.21" / "core_finance.gguf")
                llm = Llama(model_path=gguf_path, n_ctx=2048, verbose=False)
                out = llm(prompt, max_tokens=max_tokens, temperature=temperature)
                return out["choices"][0]["text"].strip()
            except Exception as e:
                print(f"[Core] llama-cpp error: {e}")
                model_name = OLLAMA_MODEL'''

NEW = '''        if model_name == "romul-finance":
            try:
                from llama_cpp import Llama
                gguf_path = str(Path(_ROOT) / "models" / "v4.21" / "core_finance_llama-bpe.gguf")
                if not Path(gguf_path).exists():
                    gguf_path = str(Path(_ROOT) / "models" / "v4.21" / "core_finance.gguf")
                llm = Llama(model_path=gguf_path, n_ctx=2048, verbose=False)
                out = llm(
                    prompt,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    top_p=0.9,
                    repeat_penalty=1.5,
                    frequency_penalty=0.5,
                )
                return out["choices"][0]["text"].strip()
            except Exception as e:
                print(f"[Core] llama-cpp error: {e}")
                model_name = OLLAMA_MODEL'''

if OLD not in text:
    print("НЕТ СОВПАДЕНИЙ — llama-cpp блок не найден")
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: llama-cpp — repeat_penalty=1.5, frequency_penalty=0.5, core_finance_llama-bpe.gguf")