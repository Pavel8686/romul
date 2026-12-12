"""V4.2.1: /code [--test] — sandbox + автозапуск кода.
Идемпотентно. Бэкап: scripts/chat.py.bak.v421
"""
import shutil
from pathlib import Path

CHAT = Path("scripts/chat.py")
BAK = Path("scripts/chat.py.bak.v421")

# 1. /code — добавить --test (заменить блок 366-386)
OLD_CODE = '''        elif cmd == "/code":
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
'''

NEW_CODE = '''        elif cmd == "/code":
            # V4.2.1: /code [--test] <задача>
            use_test = False
            if args and args[0] == "--test":
                use_test = True
                args = args[1:]
            if not args:
                print("Использование: /code [--test] <задача>")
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
                if use_test:
                    try:
                        from sandbox import run as sandbox_run
                        r = sandbox_run(code, test_call=None, timeout=5)
                        if r["ok"]:
                            out = r["stdout"] or "(no output)"
                            print(f"  [test: OK — {out} ({r['elapsed']}s)]")
                        else:
                            err = r["error"] or r["stderr"] or "unknown"
                            print(f"  [test: FAIL — {err[:200]} ({r['elapsed']}s)]")
                    except Exception as e:
                        print(f"  [test: ERROR — {type(e).__name__}: {e}]")
'''

# 2. /help — обновить строку /code
HELP_OLD = "  /code <задача>               — CodeGenerator: код + ast.parse (v4.2)"
HELP_NEW = "  /code [--test] <задача>      — CodeGenerator: код + ast.parse + sandbox (v4.2.1)"


def main():
    if not CHAT.exists():
        print(f"FAIL: {CHAT} не найден")
        return 1
    src = CHAT.read_text(encoding="utf-8")

    applied = []

    if 'elif cmd == "/code":' in src and "use_test = False" not in src:
        if OLD_CODE in src:
            src = src.replace(OLD_CODE, NEW_CODE, 1)
            applied.append("1. /code → /code [--test] (sandbox)")
        else:
            applied.append("1. FAIL: не нашёл блок /code (366-386)")
    elif "use_test = False" in src:
        applied.append("1. /code [--test] уже есть")
    else:
        applied.append("1. FAIL: не нашёл 'elif cmd == \"/code\":'")

    if HELP_OLD in src:
        src = src.replace(HELP_OLD, HELP_NEW, 1)
        applied.append("2. /help: /code [--test]")
    elif "sandbox (v4.2.1)" in src:
        applied.append("2. /help уже обновлён")
    else:
        applied.append("2. WARN: не нашёл строку /code в /help")

    for a in applied:
        print("  " + a)

    if any("FAIL" in a for a in applied):
        print("\nПатч НЕ применён (есть FAIL). chat.py не изменён.")
        return 2

    if not BAK.exists():
        shutil.copy2(CHAT, BAK)
        print(f"\nБэкап: {BAK}")

    CHAT.write_text(src, encoding="utf-8")
    print(f"\nOK: {CHAT} обновлён (/code [--test])")
    print("Проверка: python -m py_compile .\\scripts\\chat.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())