"""V4.2: добавить /code <задача> в chat.py (CodeGenerator).
Исправление v1: НЕ ломать try v4.0 (llm_instruct), вставить ПОСЛЕ.
Идемпотентно. Бэкап: scripts/chat.py.bak.v42b
"""
import shutil
from pathlib import Path

CHAT = Path("scripts/chat.py")
BAK = Path("scripts/chat.py.bak.v42b")

# 1. Импорт CodeGenerator — ПОСЛЕ except-блока v4.0
IMPORT_ANCHOR = "    llm_generate = generate_rag = llm_available = None"
IMPORT_NEW = IMPORT_ANCHOR + """

# V4.2: CodeGenerator (для /code) — отдельный try, не ломает v4.0
try:
    from code_generator import CodeGenerator as _CodeGenerator
    _HAS_CODEGEN = True
except Exception:
    _HAS_CODEGEN = False
    _CodeGenerator = None
"""

# 2. Ветка /code — ПЕРЕД `elif cmd == "/ask":`
ANCHOR_ASK = '        elif cmd == "/ask":'
CODE_BRANCH = '''        elif cmd == "/code":
            if not args:
                print("Использование: /code <задача>")
                return
            if not _HAS_CODEGEN:
                print("  [CodeGenerator не найден — проверь scripts/code_generator.py]")
                return
            task = " ".join(args)
            print(f"  [CodeGenerator + Qwen fallback, ast.parse...]")
            try:
                cg = _CodeGenerator(self.root)
                result = cg.generate(task, use_llm=True)
            except Exception as e:
                print(f"  [ошибка: {type(e).__name__}: {e}]")
                return
            code = result.get("code") if isinstance(result, dict) else None
            method = result.get("method") if isinstance(result, dict) else None
            valid = result.get("valid") if isinstance(result, dict) else None
            if code:
                print(f"\\n{code}")
                print(f"  [method={method}, valid={valid}]")
            else:
                err = result.get("error") if isinstance(result, dict) else "unknown"
                print(f"  [не удалось: {err}]")

'''

# 3. /help — после /generate-instruct
HELP_OLD = "  /generate-instruct <промт>   — Qwen2.5-7B: генерация (v4.0.3, ~8 tok/s, ~8 сек)"
HELP_NEW = HELP_OLD + "\n  /code <задача>               — CodeGenerator: код + ast.parse (v4.2)"


def main():
    if not CHAT.exists():
        print(f"FAIL: {CHAT} не найден")
        return 1
    src = CHAT.read_text(encoding="utf-8")
    applied = []

    # 1. Импорт
    if "_HAS_CODEGEN" not in src:
        if IMPORT_ANCHOR in src:
            src = src.replace(IMPORT_ANCHOR, IMPORT_NEW, 1)
            applied.append("1. импорт CodeGenerator добавлен (после v4.0 try)")
        else:
            applied.append("1. FAIL: не нашёл 'llm_generate = generate_rag = llm_available = None'")
    else:
        applied.append("1. импорт CodeGenerator уже есть")

    # 2. /code
    if 'elif cmd == "/code":' not in src:
        if ANCHOR_ASK in src:
            src = src.replace(ANCHOR_ASK, CODE_BRANCH + ANCHOR_ASK, 1)
            applied.append("2. /code добавлен (перед /ask)")
        else:
            applied.append("2. FAIL: не нашёл 'elif cmd == \"/ask\":'")
    else:
        applied.append("2. /code уже есть")

    # 3. /help
    if "/code <задача>" not in src:
        if HELP_OLD in src:
            src = src.replace(HELP_OLD, HELP_NEW, 1)
            applied.append("3. /help: /code добавлен")
        else:
            applied.append("3. WARN: не нашёл '/generate-instruct <промт>' в /help")
    else:
        applied.append("3. /help: /code уже есть")

    for a in applied:
        print("  " + a)

    if any("FAIL" in a for a in applied):
        print("\nПатч НЕ применён (есть FAIL). chat.py не изменён.")
        return 2

    if not BAK.exists():
        shutil.copy2(CHAT, BAK)
        print(f"\nБэкап: {BAK}")

    CHAT.write_text(src, encoding="utf-8")
    print(f"\nOK: {CHAT} обновлён (/code добавлен)")
    print("Проверка: python -m py_compile .\\scripts\\chat.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())