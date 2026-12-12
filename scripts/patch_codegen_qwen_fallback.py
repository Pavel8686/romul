"""V4.2: CodeGenerator — Qwen2.5-7B fallback вместо rugpt3small.
Идемпотентно. Бэкап: scripts/code_generator.py.bak.v42
"""
import re
import shutil
from pathlib import Path

CG = Path("scripts/code_generator.py")
BAK = Path("scripts/code_generator.py.bak.v42")

# Ищем блок, где используется rugpt3small (llm_generate) или "Использована LLM"
# Пришли фрагмент generate() — подгоню точно.
# Пока — по описанию: вставить Qwen fallback ПЕРЕД "return {" с ошибкой
ANCHOR = '        if not code:'

NEW_FALLBACK = '''        if not code:
            # V4.2: Qwen2.5-7B fallback вместо rugpt3small (125M, не instruct)
            if use_llm:
                try:
                    from llm_instruct import generate as llm_generate
                    prompt = (
                        f"Ты — Python-разработчик. Напиши функцию или класс для задачи: "
                        f"{description}.\\nТолько код, без объяснений и markdown. "
                        f"Используй `def` или `class`. Код должен быть валидным Python 3.11+."
                    )
                    print(f"  [Qwen2.5-7B fallback...]")
                    code_raw = llm_generate(prompt, max_tokens=400, temperature=0.2)
                    code = code_raw.replace("```python", "").replace("```", "").strip()
                    import ast as _ast
                    _ast.parse(code)
                    return {
                        "description": description,
                        "code": code,
                        "method": "qwen",
                        "valid": True,
                        "error": None,
                        "lines": code.count("\\n") + 1,
                        "timestamp": __import__("datetime").datetime.now().isoformat(),
                    }
                except Exception as e:
                    print(f"  [Qwen fallback FAIL: {type(e).__name__}: {e}]")
            # Fallback: старая LLM (rugpt3small) — НЕ использовать, если use_llm и Qwen
'''


def main():
    if not CG.exists():
        print(f"FAIL: {CG} не найден")
        return 1
    src = CG.read_text(encoding="utf-8")
    if "V4.2: Qwen2.5-7B fallback" in src:
        print("OK: V4.2 уже применён")
        return 0
    if ANCHOR not in src:
        print("FAIL: не нашёл '        if not code:'")
        print("Пришли: Select-String -Path .\\scripts\\code_generator.py -Pattern 'if not code|rugpt|llm_generate|Использована LLM' -Context 1,5")
        return 2
    if not BAK.exists():
        shutil.copy2(CG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(ANCHOR, NEW_FALLBACK, 1)
    CG.write_text(src, encoding="utf-8")
    print(f"OK: {CG} обновлён (Qwen fallback)")
    print("Проверка: python .\\scripts\\test_coding_v2.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())