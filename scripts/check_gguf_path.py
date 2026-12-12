"""V4.0: диагностика пути к GGUF — что видит llm_instruct."""
import os
import sys
from pathlib import Path

print("cwd:", os.getcwd())
print("sys.path[0]:", sys.path[0])

# 1. файл на диске
for p in [
    "models/v4.0/saiga-7b.Q4_K_M.gguf",
    "D:/Romul/models/v4.0/saiga-7b.Q4_K_M.gguf",
    str(Path(__file__).resolve().parent.parent / "models/v4.0/saiga-7b.Q4_K_M.gguf"),
]:
    pp = Path(p)
    print(f"  {p!r}: exists={pp.exists()}, size={pp.stat().st_size if pp.exists() else 0}")

# 2. что видит llm_instruct
sys.path.insert(0, "scripts")
try:
    import llm_instruct as L
    print("\nllm_instruct._MODEL_PATH:", L._MODEL_PATH)
    print("llm_instruct.is_available():", L.is_available())
    try:
        L._load()
        print("_load() OK")
    except Exception as e:
        print(f"_load() FAIL: {type(e).__name__}: {e}")
except Exception as e:
    print(f"import llm_instruct FAIL: {e}")