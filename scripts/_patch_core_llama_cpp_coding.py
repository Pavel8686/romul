# G:\Romul\scripts\_patch_core_llama_cpp_coding.py
"""Core._llm: core_coding → llama-cpp-python (аналогично romul-finance)."""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "core_v2.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4222coding"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

if "core_coding_llama-bpe" in text:
    print("SKIP: core_coding уже есть")
    sys.exit(0)

# Найти конец romul-finance блока (от "if model_name == romul-finance" до "r = requests.post")
m = re.search(
    r'(            if model_name == "romul-finance":.*?)(\n            r = requests\.post\()',
    text, re.DOTALL,
)
if not m:
    print("НЕТ romul-finance блока")
    sys.exit(1)

ROMUL_BLOCK = m.group(1)

CODING_BLOCK = '''
            # V4.22.2: core_coding — llama-cpp-python
            if model_name == "core_coding":
                try:
                    from llama_cpp import Llama
                    gguf_path = str(Path(_ROOT) / "models" / "v4.21" / "core_coding_llama-bpe.gguf")
                    llm = Llama(model_path=gguf_path, n_ctx=2048, verbose=False)
                    out = llm(prompt, max_tokens=max_tokens, temperature=temperature,
                              top_p=0.9, repeat_penalty=1.5, frequency_penalty=0.5)
                    return out["choices"][0]["text"].strip()
                except Exception as e:
                    print(f"[Core] llama-cpp coding error: {e}")
                    model_name = OLLAMA_MODEL'''

text = text.replace(ROMUL_BLOCK, ROMUL_BLOCK + CODING_BLOCK, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: core_coding → llama-cpp")