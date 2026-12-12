"""V4.4.2: chat.py — pytest summary (re.search).
Проблема: summary пустой ('1 error', не 'passed/failed').
Идемпотентно. Бэкап: scripts/chat.py.bak.v442
"""
import shutil
from pathlib import Path

CHAT = Path("scripts/chat.py")
BAK = Path("scripts/chat.py.bak.v442")

OLD = '''                                out = proc.stdout or proc.stderr or ""
                                # summary line
                                summary = [l for l in out.splitlines() if " passed" in l or " failed" in l or " error" in l]
                                summary = summary[-1] if summary else "(no summary)"
                                ok = proc.returncode == 0
                                print(f"  [pytest: {'OK' if ok else 'FAIL'} — {summary.strip()}]")
'''

NEW = '''                                out = proc.stdout or proc.stderr or ""
                                import re as _re
                                m = _re.search(r"(\\d+ (?:passed|failed|error))", out)
                                summary = m.group(1) if m else "(no summary)"
                                ok = proc.returncode == 0
                                print(f"  [pytest: {'OK' if ok else 'FAIL'} — {summary}]")
'''


def main():
    if not CHAT.exists():
        print(f"FAIL: {CHAT} не найден")
        return 1
    src = CHAT.read_text(encoding="utf-8")
    if "V4.4.2: pytest summary" in src or "pytest summary (re.search)" in src:
        print("OK: summary уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл 'summary = [l for l in out.splitlines()'")
        print("Пришли: Get-Content .\\scripts\\chat.py | Select-Object -Skip 395 -First 20")
        return 2
    if not BAK.exists():
        shutil.copy2(CHAT, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    CHAT.write_text(src, encoding="utf-8")
    print(f"OK: {CHAT} обновлён (pytest summary)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())