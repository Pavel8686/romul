"""
scripts/apply_v3.30_A.py
v3.30 шаг A: /unknown discard + retry_unknown (фикс парсинга + лог).

- A1: chat.py — _is_garbage_unknown() + _cmd_unknown_discard() + elif-ветка + /help
- A2: self_learning.py — устойчивый парсинг task + method= в лог
- Guard'ы до/после, ast.parse, откат из .bak при ошибке, сохранение BOM.

Запуск:  python scripts\apply_v3.30_A.py
"""
import ast
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHAT = ROOT / "scripts" / "chat.py"
SL   = ROOT / "scripts" / "self_learning.py"
CHAT_BAK = ROOT / "scripts" / "chat.py.bak_v3.29_A"
SL_BAK   = ROOT / "scripts" / "self_learning.py.bak_v3.29_A"


# ---------- утилиты ----------

def read_source(path: Path):
    """Читает файл, возвращает (text, has_bom). Сохраняет newline-стиль."""
    raw = path.read_bytes()
    has_bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")  # снимет BOM если есть
    return text, has_bom


def write_source(path: Path, text: str, has_bom: bool):
    """Пишет файл обратно с/без BOM, LF/CRLF по факту (не меняем)."""
    # Определить преобладающий newline в исходнике
    crlf = text.count("\r\n")
    lf_only = text.count("\n") - crlf
    newline = "\r\n" if crlf >= lf_only else "\n"
    # Нормализуем, потом восстановим нужный newline
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if newline == "\r\n":
        normalized = normalized.replace("\n", "\r\n")
    data = normalized.encode("utf-8")
    if has_bom:
        data = b"\xef\xbb\xbf" + data
    path.write_bytes(data)


def guard(cond, msg):
    if not cond:
        print(f"  ✗ GUARD: {msg}")
        sys.exit(1)
    print(f"  ✓ {msg}")


def restore():
    print("  ⚠️  Откат из .bak...")
    if CHAT_BAK.exists():
        shutil.copy2(CHAT_BAK, CHAT)
        print(f"    восстановлен {CHAT.name} из .bak")
    if SL_BAK.exists():
        shutil.copy2(SL_BAK, SL)
        print(f"    восстановлен {SL.name} из .bak")


def insert_before_line(text, anchor_line, snippet, expected_indent=0):
    """Вставляет snippet ПЕРЕД строкой, где line.strip() == anchor_line (первое вхождение).
    snippet должен начинаться с \n (или его добавим)."""
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        if ln.strip() == anchor_line:
            if not snippet.endswith("\n"):
                snippet = snippet + "\n"
            if not snippet.startswith("\n"):
                snippet = "\n" + snippet
            new_text = "\n".join(lines[:i]) + snippet + "\n".join(lines[i:])
            return new_text, i + 1
    return None, -1


def insert_after_line(text, anchor_line, snippet):
    """Вставляет snippet ПОСЛЕ первой строки, где strip == anchor_line."""
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        if ln.strip() == anchor_line:
            if not snippet.startswith("\n"):
                snippet = "\n" + snippet
            if not snippet.endswith("\n"):
                snippet = snippet + "\n"
            new_text = "\n".join(lines[:i+1]) + snippet + "\n".join(lines[i+1:])
            return new_text, i + 2
    return None, -1


# ---------- A1: chat.py ----------

HELPER = '''def _is_garbage_unknown(rec):
    """v3.30: эвристика мусора для /unknown discard.

    True, если запись — очевидный мусор:
    - пустая
    - source == 'smalltalk'
    - первая строка короче 6 символов
    - в content нет 'Task:' (значит это не задача кодинга)
    - начинается с приветствия/smalltalk-служебного
    """
    content = (rec.get("content") or "").strip()
    if not content:
        return True
    if rec.get("source") == "smalltalk":
        return True
    first = content.split("\\n")[0].strip()
    first_low = first.lower()
    if len(first) < 6:
        return True
    if "Task:" not in content:
        return True
    junk = (
        "task: привет", "task: hi", "task: hello", "task: как дела",
        "task: smalltalk", "task: version", "task: help",
    )
    if first_low.startswith(junk):
        return True
    return False
'''

METHOD = '''    def _cmd_unknown_discard(self, args):
        """v3.30: /unknown discard [--all | --id mem_XXXX] [--dry-run]

        Без флагов — помечает discard только очевидный мусор.
        Статус в UnknownMemory называется 'discard' (не 'discarded').
        """
        um = self.self_learning.unknown
        pending = um.list_all(status="pending")
        if not pending:
            print("  Pending пуст.")
            return

        dry_run = "--dry-run" in args

        if "--all" in args:
            targets = pending
            mode = "all"
        elif "--id" in args:
            i = args.index("--id")
            want = args[i + 1] if i + 1 < len(args) else None
            if not want:
                print("  Использование: /unknown discard --id mem_XXXX")
                return
            targets = [r for r in pending if r.get("id") == want]
            mode = "id=" + want
        else:
            targets = [r for r in pending if _is_garbage_unknown(r)]
            mode = "garbage (auto)"

        if not targets:
            print("  Нечего помечать (режим: " + mode + ").")
            return

        print("\\n  Режим: " + mode + ("  [DRY-RUN]" if dry_run else ""))
        print("  Кандидатов на discard: " + str(len(targets)))
        for r in targets:
            first = (r.get("content") or "").split("\\n")[0][:70]
            print("    - " + str(r.get("id")) + " [" + str(r.get("source")) + "]: " + repr(first))

        if dry_run:
            print("\\n  DRY-RUN: изменений нет.")
            return

        ans = input("\\n  Подтвердить discard? [y/N]: ").strip().lower()
        if ans != "y":
            print("  Отменено.")
            return

        ok = 0
        for r in targets:
            try:
                if um.mark_discard(r["id"], reason="v3.30 /unknown discard (" + mode + ")"):
                    ok += 1
                else:
                    print("  ⚠️ " + str(r["id"]) + ": mark_discard вернул False")
            except Exception as e:
                print("  ❌ " + str(r["id"]) + ": " + str(e))

        remaining = um.list_all(status="pending")
        print("\\n  ✅ Помечено discard: " + str(ok))
        print("  Pending осталось: " + str(len(remaining)))
'''

ELIF_BRANCH = '''        elif cmd == "/unknown" and args and args[0] == "discard":
            self._cmd_unknown_discard(args[1:])
'''

HELP_LINE = '  /unknown discard [--all|--id mem_XXXX] [--dry-run]  — очистка мусора (v3.30)'


def patch_chat():
    print("\n[A1] chat.py")
    text, has_bom = read_source(CHAT)
    original = text
    print(f"  read: {len(text)} символов, BOM={has_bom}")

    guard("class RomulChat:" in text, "класс RomulChat присутствует")
    guard('elif cmd == "/unknown":' in text, 'ветка elif cmd == "/unknown" присутствует')
    guard('elif cmd == "/force-learn":' in text, 'ветка elif cmd == "/force-learn" присутствует')
    guard('if __name__ == "__main__":' in text, 'if __name__ == "__main__" присутствует')
    guard("_cmd_unknown_discard" not in text, "метод _cmd_unknown_discard отсутствует (не дублируем)")

    # 1) Helper перед class RomulChat:
    new_text, ln = insert_before_line(text, "class RomulChat:", HELPER)
    guard(new_text is not None, f"helper _is_garbage_unknown вставлен (перед class RomulChat:, строка {ln})")
    text = new_text

    # 2) elif-ветка после elif cmd == "/unknown":  (перед elif cmd == "/force-learn":)
    new_text, ln = insert_before_line(text, 'elif cmd == "/force-learn":', ELIF_BRANCH)
    guard(new_text is not None, f"elif /unknown discard вставлен (перед /force-learn, строка {ln})")
    text = new_text

    # 3) Метод _cmd_unknown_discard — перед if __name__ на отступе 4 (внутри класса)
    new_text, ln = insert_before_line(text, 'if __name__ == "__main__":', METHOD)
    guard(new_text is not None, f"метод _cmd_unknown_discard вставлен (перед if __name__, строка {ln})")
    text = new_text

    # 4) Строка в /help — после существующей /unknown
    anchor = "  /unknown                     — показать unknown-записи"
    guard(anchor in text, "строка /help для /unknown найдена")
    text = text.replace(anchor, anchor + "\n" + HELP_LINE, 1)

    # 5) ast.parse
    try:
        ast.parse(text)
    except SyntaxError as e:
        print(f"  ✗ SyntaxError после патча: {e}")
        restore()
        sys.exit(1)
    print("  ✓ ast.parse OK")

    # 6) Guard после — ключевые строки на месте, метод внутри класса
    guard("def _is_garbage_unknown(rec):" in text, "helper вставлен")
    guard("def _cmd_unknown_discard(self, args):" in text, "метод вставлен")
    guard('elif cmd == "/unknown" and args and args[0] == "discard":' in text, "elif-ветка вставлена")
    guard(HELP_LINE in text, "строка /help вставлена")

    # Проверка: метод до if __name__ и на отступе 4
    idx_method = text.find("def _cmd_unknown_discard")
    idx_main   = text.find('if __name__ == "__main__":')
    guard(idx_method != -1 and idx_main != -1 and idx_method < idx_main,
          "_cmd_unknown_discard стоит ДО if __name__ (не попадёт в него)")
    line_start = text.rfind("\n", 0, idx_method) + 1
    guard(text[line_start:line_start+4] == "    ",
          "_cmd_unknown_discard на отступе 4 (внутри класса)")

    write_source(CHAT, text, has_bom)
    print(f"  ✓ записан {CHAT.name}: {len(original)} → {len(text)} символов")


# ---------- A2: self_learning.py ----------

OLD_TASK_PARSE = '''            task = content.split("\\n")[0].replace("Task:", "").strip()
            if not task:
                failed += 1
                continue
'''

NEW_TASK_PARSE = '''            # v3.30: устойчивый парсинг — ищем строку, начинающуюся с 'Task:'
            task = ""
            for line in content.split("\\n"):
                line = line.strip()
                if line.startswith("Task:"):
                    task = line[len("Task:"):].strip()
                    break
            if not task:
                # fallback: первая непустая строка без 'Error:'
                for line in content.split("\\n"):
                    line = line.strip()
                    if line and not line.startswith("Error:"):
                        task = line
                        break
            if not task:
                failed += 1
                print(f"  ❌ {rec['id']}: не удалось извлечь task из content")
                continue
'''

OLD_NOLOG = '''                if not code:
                    failed += 1
                    print(f"  ❌ {rec['id']}: нет кода ({task[:40]})")
                    continue
'''

NEW_NOLOG = '''                if not code:
                    failed += 1
                    method = result.get("method", "?")
                    print(f"  ❌ {rec['id']}: нет кода (method={method}, task={task[:40]!r})")
                    continue
'''


def patch_self_learning():
    print("\n[A2] self_learning.py")
    text, has_bom = read_source(SL)
    original = text
    print(f"  read: {len(text)} символов, BOM={has_bom}")

    guard("def retry_unknown(self, limit=50):" in text, "метод retry_unknown присутствует")
    guard(OLD_TASK_PARSE in text, "старый парсинг task найден")
    guard(OLD_NOLOG in text, "старый лог 'нет кода' найден")

    text = text.replace(OLD_TASK_PARSE, NEW_TASK_PARSE, 1)
    guard('for line in content.split("\\n"):' in text, "новый парсинг task вставлен")

    text = text.replace(OLD_NOLOG, NEW_NOLOG, 1)
    guard('method = result.get("method", "?")' in text, "лог method= вставлен")

    try:
        ast.parse(text)
    except SyntaxError as e:
        print(f"  ✗ SyntaxError после патча: {e}")
        restore()
        sys.exit(1)
    print("  ✓ ast.parse OK")

    write_source(SL, text, has_bom)
    print(f"  ✓ записан {SL.name}: {len(original)} → {len(text)} символов")


def main():
    print("=" * 70)
    print("apply_v3.30_A.py — шаг A: /unknown discard + retry_unknown")
    print("=" * 70)

    # Guard до
    print("\n[Guard до]")
    guard(CHAT.exists(), f"{CHAT} существует")
    guard(SL.exists(),   f"{SL} существует")
    guard(CHAT_BAK.exists(), f"бэкап {CHAT_BAK.name} существует")
    guard(SL_BAK.exists(),   f"бэкап {SL_BAK.name} существует")

    try:
        patch_chat()
        patch_self_learning()
    except SystemExit:
        raise
    except Exception as e:
        print(f"\n  💥 Непредвиденная ошибка: {e}")
        restore()
        sys.exit(1)

    print("\n" + "=" * 70)
    print("✅ ГОТОВО. Шаг A применён.")
    print("=" * 70)
    print("""
Дальше:
  python scripts\\chat.py
  > /unknown discard --dry-run
  > /unknown discard
  > /unknown
  > /learn retry-unknown
  > /quit

Если что-то не так — откат:
  copy scripts\\chat.py.bak_v3.29_A scripts\\chat.py
  copy scripts\\self_learning.py.bak_v3.29_A scripts\\self_learning.py
""")


if __name__ == "__main__":
    main()