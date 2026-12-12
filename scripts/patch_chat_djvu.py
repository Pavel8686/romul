"""V4.10j: chat.py — /djvu scan [--limit N] [--skip name].
Идемпотентно. Бэкап: scripts/chat.py.bak.v410j
"""
import shutil
from pathlib import Path

CHAT = Path("scripts/chat.py")
BAK = Path("scripts/chat.py.bak.v410j")

OLD_INBOX = '''        elif cmd == "/inbox":'''

NEW_INBOX = '''        elif cmd == "/djvu":
            # V4.10j: /djvu scan [--limit N] [--skip name]
            if not args or args[0] != "scan":
                print("Использование: /djvu scan [--limit N] [--skip name]")
                return
            rest = args[1:]
            limit = None
            skip = []
            i = 0
            while i < len(rest):
                if rest[i] == "--limit" and i + 1 < len(rest):
                    limit = int(rest[i + 1]); i += 2
                elif rest[i] == "--skip" and i + 1 < len(rest):
                    skip.append(rest[i + 1]); i += 2
                else:
                    i += 1
            try:
                from djvu_processor import process_all
                process_all(limit=limit, skip=skip)
            except Exception as e:
                print(f"  [djvu ERROR: {type(e).__name__}: {e}]")

        elif cmd == "/inbox":'''

OLD_HELP = '''  /inbox scan|stats            — обработка inbox (+ scan --retrain) (V3.22)'''
NEW_HELP = '''  /inbox scan|stats            — обработка inbox (+ scan --retrain) (V3.22)
  /djvu scan [--limit N] [--skip name]  — DJVU отдельно (V4.10j)'''

def main():
    if not CHAT.exists():
        print(f"FAIL: {CHAT} не найден")
        return 1
    src = CHAT.read_text(encoding="utf-8")
    applied = []

    if 'elif cmd == "/djvu"' not in src:
        if OLD_INBOX in src:
            src = src.replace(OLD_INBOX, NEW_INBOX, 1)
            applied.append("1. /djvu scan")
        else:
            applied.append("1. WARN: не нашёл 'elif cmd == \"/inbox\":'")
    else:
        applied.append("1. /djvu уже есть")

    if "/djvu scan" not in src:
        if OLD_HELP in src:
            src = src.replace(OLD_HELP, NEW_HELP, 1)
            applied.append("2. /help: /djvu")
        else:
            applied.append("2. WARN: не нашёл '/inbox scan|stats' в /help")
    else:
        applied.append("2. /djvu в /help уже есть")

    for a in applied:
        print("  " + a)

    if any("WARN" in a for a in applied):
        print("\n⚠️ Часть не применена.")
        return 2

    if not BAK.exists():
        shutil.copy2(CHAT, BAK)
        print(f"\nБэкап: {BAK}")

    CHAT.write_text(src, encoding="utf-8")
    print(f"\nOK: {CHAT} обновлён (/djvu scan)")
    print("Проверка: python -m py_compile .\\scripts\\chat.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())