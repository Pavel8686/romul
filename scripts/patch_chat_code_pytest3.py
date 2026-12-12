"""V4.4.3: chat.py — pytest: вывод stdout при FAIL (30 строк).
Идемпотентно. Бэкап: scripts/chat.py.bak.v443
"""
import shutil
from pathlib import Path

CHAT = Path("scripts/chat.py")
BAK = Path("scripts/chat.py.bak.v443")

OLD = '''                                ok = proc.returncode == 0
                                print(f"  [pytest: {'OK' if ok else 'FAIL'} — {summary}]")
'''

NEW = '''                                ok = proc.returncode == 0
                                print(f"  [pytest: {'OK' if ok else 'FAIL'} — {summary}]")
                                if not ok:
                                    # V4.4.3: показать последние 30 строк при FAIL
                                    tail = "\\n".join(out.splitlines()[-30:])
                                    if tail.strip():
                                        print(f"  [pytest tail]\\n{tail}")
'''


def main():
    if not CHAT.exists():
        print(f"FAIL: {CHAT} не найден")
        return 1
    src = CHAT.read_text(encoding="utf-8")
    if "V4.4.3: показать последние 30 строк" in src:
        print("OK: V4.4.3 уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл 'ok = proc.returncode == 0' + print pytest")
        print("Пришли: Get-Content .\\scripts\\chat.py | Select-Object -Skip 412 -First 12")
        return 2
    if not BAK.exists():
        shutil.copy2(CHAT, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    CHAT.write_text(src, encoding="utf-8")
    print(f"OK: {CHAT} обновлён (pytest tail)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())