"""V4.10l: chat.py — /inbox scan --limit N (точный OLD).
Идемпотентно. Бэкап: scripts/chat.py.bak.v410l3
"""
import shutil
from pathlib import Path

CHAT = Path("scripts/chat.py")
BAK = Path("scripts/chat.py.bak.v410l3")

# Точный OLD (с UTF-8)
OLD = '''            if sub == "scan":
                # V3.22: --retrain — форс-переобучение LoRA после scan
                auto_retrain = "--retrain" in args
                if auto_retrain:
                    print("  [V3.22] scan + форс-переобучение LoRA (check_all force=True)")
                self.inbox.scan(auto_learn=True)'''

NEW = '''            if sub == "scan":
                # V3.22: --retrain — форс-переобучение LoRA после scan
                auto_retrain = "--retrain" in args
                if auto_retrain:
                    print("  [V3.22] scan + форс-переобучение LoRA (check_all force=True)")
                # V4.10l: --limit N
                limit = None
                if "--limit" in args:
                    i = args.index("--limit")
                    if i + 1 < len(args):
                        try:
                            limit = int(args[i + 1])
                        except ValueError:
                            print(f"  [limit: {args[i+1]} не число]")
                self.inbox.scan(auto_learn=True, limit=limit)'''

def main():
    if not CHAT.exists():
        print(f"FAIL: {CHAT} не найден")
        return 1
    src = CHAT.read_text(encoding="utf-8")
    if "V4.10l: --limit N" in src:
        print("OK: V4.10l уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл точный OLD (5 строк)")
        print("Пришли: Get-Content .\\scripts\\chat.py -Encoding UTF8 | Select-Object -Skip 920 -First 10")
        return 2
    if not BAK.exists():
        shutil.copy2(CHAT, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    CHAT.write_text(src, encoding="utf-8")
    print(f"OK: {CHAT} обновлён (/inbox scan --limit N)")
    print("Проверка: python -m py_compile .\\scripts\\chat.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())