"""
scripts/apply_v3.30_A2b_final.py
v3.30 шаг A2b (финал): A1b + A2b, БЕЗ A1c (A1c уже применён).

A1b: chat.py — обработка 'discard' ВНУТРИ существующей ветки
     elif cmd == "/unknown": (строка 275), + удаление мёртвого отдельного
     elif-с-discard (строка 284).
A2b: self_learning.py — retry_unknown: фильтр tasks принимает задачи
     без 'Task:' по эвристике (password_issues, paginate_feed, реализуй...).

CRLF-safe. ast.parse до записи. Откат из .bak_v3.30_A2b_final при ошибке.

Запуск:  python scripts\apply_v3.30_A2b_final.py
"""
import ast
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHAT = ROOT / "scripts" / "chat.py"
SL = ROOT / "scripts" / "self_learning.py"
CHAT_BAK = ROOT / "scripts" / "chat.py.bak_v3.30_A2b_final"
SL_BAK = ROOT / "scripts" / "self_learning.py.bak_v3.30_A2b_final"


def read_source(path: Path):
    raw = path.read_bytes()
    has_bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    had_crlf = "\r\n" in text
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text, has_bom, had_crlf


def write_source(path: Path, text: str, has_bom: bool, had_crlf: bool):
    if had_crlf:
        text = text.replace("\n", "\r\n")
    data = text.encode("utf-8")
    if has_bom:
        data = b"\xef\xbb\xbf" + data
    path.write_bytes(data)


def guard(cond, msg):
    if not cond:
        print(f"  X GUARD: {msg}")
        sys.exit(1)
    print(f"  OK {msg}")


def backup(path: Path, bak: Path):
    shutil.copy2(path, bak)
    print(f"  OK backup: {bak.name}")


def restore():
    if CHAT_BAK.exists():
        shutil.copy2(CHAT_BAK, CHAT)
        print(f"  rollback {CHAT.name}")
    if SL_BAK.exists():
        shutil.copy2(SL_BAK, SL)
        print(f"  rollback {SL.name}")


# =========================================================
# A1b для chat.py
# =========================================================

# Старый блок (строки 275–282): обычный /unknown без discard
OLD_UNKNOWN_BLOCK = (
    '        elif cmd == "/unknown":\n'
    '            records = self.unknown.list_all()\n'
    '            if not records:\n'
    '                print("Unknown пуст.")\n'
    '            else:\n'
    '                for r in records:\n'
    '                    print(f"  [{r[\'status\']}] {r[\'id\']}: retries={r[\'retries\']}, "\n'
    '                          f"force={r[\'force_attempts\']}, \'{r[\'content\'][:50]}\'")\n'
)

# Новый блок: discard обрабатываем ВНУТРИ
NEW_UNKNOWN_BLOCK = (
    '        elif cmd == "/unknown":\n'
    '            # v3.30-A1b: discard обрабатываем ВНУТРИ этой ветки\n'
    '            if args and args[0] == "discard":\n'
    '                self._cmd_unknown_discard(args[1:])\n'
    '            else:\n'
    '                records = self.unknown.list_all()\n'
    '                if not records:\n'
    '                    print("Unknown пуст.")\n'
    '                else:\n'
    '                    for r in records:\n'
    '                        print(f"  [{r[\'status\']}] {r[\'id\']}: retries={r[\'retries\']}, "\n'
    '                              f"force={r[\'force_attempts\']}, \'{r[\'content\'][:50]}\'")\n'
)

# Мёртвый отдельный elif-с-discard (строки 284–285)
DEAD_ELIF = (
    '        elif cmd == "/unknown" and args and args[0] == "discard":\n'
    '            self._cmd_unknown_discard(args[1:])\n'
)


def patch_chat():
    print("\n[A1b] chat.py")
    text, has_bom, had_crlf = read_source(CHAT)
    original = text
    print(f"  read: {len(text)} chars, BOM={has_bom}, CRLF={had_crlf}")

    print("\n  Guard до")
    guard('elif cmd == "/unknown":' in text, "ветка elif /unknown присутствует")
    guard(OLD_UNKNOWN_BLOCK in text, "старый блок /unknown найден (275-282)")
    guard(DEAD_ELIF in text, "мёртвый elif-с-discard найден (284-285)")
    guard("def _cmd_unknown_discard" in text, "метод _cmd_unknown_discard присутствует")
    guard("v3.30-A1b: discard обрабатываем ВНУТРИ" not in text, "A1b ещё не применён (нет дубля)")

    print("\n  Патч")
    text = text.replace(OLD_UNKNOWN_BLOCK, NEW_UNKNOWN_BLOCK, 1)
    guard('v3.30-A1b: discard обрабатываем ВНУТРИ' in text, "A1b: новый блок /unknown вставлен")

    text = text.replace(DEAD_ELIF, "", 1)
    guard(DEAD_ELIF not in text, "A1b: мёртвый elif-с-discard удалён")

    print("\n  Проверка")
    try:
        ast.parse(text)
        print("  OK ast.parse")
    except SyntaxError as e:
        print(f"  X SyntaxError: {e}")
        restore()
        sys.exit(1)

    write_source(CHAT, text, has_bom, had_crlf)
    print(f"  OK written {CHAT.name}: {len(original)} -> {len(text)} chars (CRLF={had_crlf})")


# =========================================================
# A2b для self_learning.py
# =========================================================

# Старый фильтр (после A2): pending + tasks = [r for r in pending if "Task:" in ...]
OLD_TASKS_FILTER = (
    '        pending = self.unknown.list_all(status="pending")\n'
    '        tasks = [r for r in pending if "Task:" in r.get("content", "")]\n'
    '        if limit:\n'
    '            tasks = tasks[:limit]\n'
)

NEW_TASKS_FILTER = (
    '        pending = self.unknown.list_all(status="pending")\n'
    '        # v3.30-A2b: принимаем задачи и без \'Task:\' — по эвристике\n'
    '        tasks = []\n'
    '        for r in pending:\n'
    '            content = (r.get("content") or "").strip()\n'
    '            if not content:\n'
    '                continue\n'
    '            if "Task:" in content:\n'
    '                tasks.append(r)\n'
    '                continue\n'
    '            low = content.lower()\n'
    '            coding_markers = (\n'
    '                "password_issues", "paginate_feed",\n'
    '                "реализуй", "напиши функци", "напиши генератор",\n'
    '                "def ", "функци", "генератор",\n'
    '            )\n'
    '            non_coding = (\n'
    '                "привет", "как дела", "как его счит", "что такое",\n'
    '                "hi", "hello",\n'
    '            )\n'
    '            if any(m in low for m in non_coding):\n'
    '                continue\n'
    '            if any(m in low for m in coding_markers):\n'
    '                tasks.append(r)\n'
    '        if limit:\n'
    '            tasks = tasks[:limit]\n'
)

# Лог: добавить pending=N
OLD_LOG_LINE = '        print(f"\\n  retry_unknown: {len(tasks)} задач кодинга")\n'
NEW_LOG_LINE = '        print(f"\\n  retry_unknown: {len(tasks)} задач кодинга (pending={len(pending)})")\n'


def patch_self_learning():
    print("\n[A2b] self_learning.py")
    text, has_bom, had_crlf = read_source(SL)
    original = text
    print(f"  read: {len(text)} chars, BOM={has_bom}, CRLF={had_crlf}")

    print("\n  Guard до")
    guard("def retry_unknown(self, limit=50):" in text, "метод retry_unknown присутствует")
    guard(OLD_TASKS_FILTER in text, "старый фильтр tasks найден")
    guard('v3.30-A2b: принимаем задачи и без' not in text, "A2b ещё не применён (нет дубля)")

    print("\n  Патч")
    text = text.replace(OLD_TASKS_FILTER, NEW_TASKS_FILTER, 1)
    guard('v3.30-A2b: принимаем задачи и без' in text, "A2b: новый фильтр tasks вставлен")

    if OLD_LOG_LINE in text:
        text = text.replace(OLD_LOG_LINE, NEW_LOG_LINE, 1)
        guard('(pending={len(pending)})' in text, "A2b: лог обновлён (pending=N)")
    else:
        print("  WARN старый лог 'retry_unknown: N задач' не найден — пропускаем лог")

    print("\n  Проверка")
    try:
        ast.parse(text)
        print("  OK ast.parse")
    except SyntaxError as e:
        print(f"  X SyntaxError: {e}")
        restore()
        sys.exit(1)

    write_source(SL, text, has_bom, had_crlf)
    print(f"  OK written {SL.name}: {len(original)} -> {len(text)} chars (CRLF={had_crlf})")


def main():
    print("=" * 70)
    print("apply_v3.30_A2b_final.py - A1b + A2b (без A1c)")
    print("=" * 70)

    print("\n[Guard до]")
    guard(CHAT.exists(), f"{CHAT} exists")
    guard(SL.exists(), f"{SL} exists")

    print("\n[Backup]")
    backup(CHAT, CHAT_BAK)
    backup(SL, SL_BAK)

    try:
        patch_chat()
        patch_self_learning()
    except SystemExit:
        raise
    except Exception as e:
        print(f"\n  CRASH: {e}")
        restore()
        sys.exit(1)

    print("\n" + "=" * 70)
    print("DONE: A2b (A1b + A2b) applied.")
    print("=" * 70)
    print("""
Дальше:
  python scripts\\chat.py
  > /unknown discard --dry-run
  > /unknown discard
  > /unknown
  > /learn retry-unknown
  > /quit

Откат:
  copy scripts\\chat.py.bak_v3.30_A2b_final scripts\\chat.py
  copy scripts\\self_learning.py.bak_v3.30_A2b_final scripts\\self_learning.py
""")


if __name__ == "__main__":
    main()