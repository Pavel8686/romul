"""V4.0.1: добавить import time в chat.py, если его нет.
Идемпотентно: если уже есть — ничего не делает.
Бэкап: scripts/chat.py.bak.v4.time
"""
import shutil
from pathlib import Path

CHAT = Path("scripts/chat.py")
BAK = Path("scripts/chat.py.bak.v4.time")

def main():
    if not CHAT.exists():
        print(f"FAIL: {CHAT} не найден")
        return 1
    src = CHAT.read_text(encoding="utf-8")

    # Уже есть?
    lines = src.splitlines()
    has_time = any(
        ln.strip() == "import time" or ln.strip().startswith("import time ")
        for ln in lines
    )
    if has_time:
        print("OK: import time уже есть в chat.py")
        return 0

    # Найдём конец первого блока импортов: последняя строка, начинающаяся с import/from,
    # в первых 120 строках.
    last_import_idx = -1
    for i, ln in enumerate(lines[:120]):
        s = ln.strip()
        if s.startswith("import ") or s.startswith("from "):
            last_import_idx = i
    if last_import_idx == -1:
        print("FAIL: не нашёл блок импортов")
        return 2

    if not BAK.exists():
        shutil.copy2(CHAT, BAK)
        print(f"Бэкап: {BAK}")

    # Вставим "import time" после последнего импорта
    new_lines = list(lines)
    new_lines.insert(last_import_idx + 1, "import time  # V4.0.1: для time.time() в /generate-instruct")
    CHAT.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    print(f"OK: import time добавлен после строки {last_import_idx + 1}")
    print("\nПроверка: python -m py_compile .\\scripts\\chat.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())