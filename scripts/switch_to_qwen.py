"""V4.0.3: переключить llm_instruct.py на Qwen2.5-7B (bartowski).
Файл: Qwen2.5-7B-Instruct-Q4_K_M.gguf (4.68 GB).
Бэкап текущей (Saiga): llm_instruct.py.bak.v403
"""
import shutil
from pathlib import Path

LI = Path("scripts/llm_instruct.py")
BAK = Path("scripts/llm_instruct.py.bak.v403")

OLD = '''_DEFAULT_GGUF = Path(__file__).resolve().parent.parent / "models" / "v4.0" / "saiga-7b.Q4_K_M.gguf"'''
NEW = '''_DEFAULT_GGUF = Path(__file__).resolve().parent.parent / "models" / "v4.0" / "Qwen2.5-7B-Instruct-Q4_K_M.gguf"'''

def main():
    if not LI.exists():
        print(f"FAIL: {LI} не найден")
        return 1
    src = LI.read_text(encoding="utf-8")
    if "Qwen2.5" in src:
        print("OK: уже Qwen2.5")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл '_DEFAULT_GGUF ... saiga-7b.Q4_K_M.gguf'")
        print("Пришли: Select-String -Path .\\scripts\\llm_instruct.py -Pattern '_DEFAULT_GGUF' -Context 0,2")
        return 2
    if not BAK.exists():
        shutil.copy2(LI, BAK)
        print(f"Бэкап (Saiga): {BAK}")
    src = src.replace(OLD, NEW, 1)
    LI.write_text(src, encoding="utf-8")
    print(f"OK: {LI} переключён на Qwen2.5-7B")
    print("Проверка: python .\\scripts\\check_gguf_path.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())