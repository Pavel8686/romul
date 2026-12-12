"""V4.0.1: добавить import time в chat.py ПЕРЕД блоком "# V4.0-PATCHED".
Идемпотентно. Бэкап: scripts/chat.py.bak.v4.time2
"""
import shutil
from pathlib import Path

CHAT = Path("scripts/chat.py")
BAK = Path("scripts/chat.py.bak.v4.time2")

def main():
    if not CHAT.exists():
        print(f"FAIL: {CHAT} не найден")
        return 1
    src = CHAT.read_text(encoding="utf-8")

    lines = src.splitlines()

    # Уже есть "import time" на уровне модуля (в первых 60 строках, не внутри try)?
    for i, ln in enumerate(lines[:60]):
        s = ln.strip()
        if s == "import time" or s.startswith("import time "):
            # Проверим, что он не внутри try: — грубо: отступ 0
            if len(ln) == len(ln.lstrip()):
                print(f"OK: import time уже есть на уровне модуля (строка {i+1})")
                return 0

    # Найдём строку "# V4.0-PATCHED" — вставим import time ПЕРЕД ней.
    marker_idx = -1
    for i, ln in enumerate(lines):
        if "# V4.0-PATCHED" in ln:
            marker_idx = i
            break
    if marker_idx == -1:
        print("FAIL: не нашёл маркер # V4.0-PATCHED")
        return 2

    if not BAK.exists():
        shutil.copy2(CHAT, BAK)
        print(f"Бэкап: {BAK}")

    new_lines = list(lines)
    new_lines.insert(marker_idx, "import time  # V4.0.1: для time.time() в /generate-instruct")
    CHAT.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    print(f"OK: import time добавлен перед строкой {marker_idx+1} (маркер # V4.0-PATCHED)")
    print("\nПроверка: python -m py_compile .\\scripts\\chat.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())