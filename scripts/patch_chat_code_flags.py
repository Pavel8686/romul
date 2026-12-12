"""V4.5.1: chat.py — /code: --review + --test в любом порядке.
Проблема: --review --test -> --test попал в task.
Фикс: while args[0] in ('--test','--review').
Идемпотентно. Бэкап: scripts/chat.py.bak.v451
"""
import shutil
from pathlib import Path

CHAT = Path("scripts/chat.py")
BAK = Path("scripts/chat.py.bak.v451")

OLD = '''            use_test = False
            use_review = False
            if args and args[0] in ("--test", "--review"):
                if args[0] == "--test":
                    use_test = True
                else:
                    use_review = True
                args = args[1:]
'''

NEW = '''            use_test = False
            use_review = False
            while args and args[0] in ("--test", "--review"):
                if args[0] == "--test":
                    use_test = True
                else:
                    use_review = True
                args = args[1:]
'''


def main():
    if not CHAT.exists():
        print(f"FAIL: {CHAT} не найден")
        return 1
    src = CHAT.read_text(encoding="utf-8")
    if "V4.5.1: --review + --test" in src:
        print("OK: V4.5.1 уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл 'use_test = False ... use_review = False'")
        print("Пришли: Get-Content .\\scripts\\chat.py | Select-Object -Skip 366 -First 12")
        return 2
    if not BAK.exists():
        shutil.copy2(CHAT, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    src = src.replace("V4.2.1: /code [--test] <задача>", "V4.2.1: /code [--test] [--review] <задача>", 1)
    CHAT.write_text(src, encoding="utf-8")
    print(f"OK: {CHAT} обновлён (V4.5.1: 2 флага)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())