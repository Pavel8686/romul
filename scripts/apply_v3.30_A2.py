"""
scripts/apply_v3.30_A2.py
v3.30 шаг A2: фикс парсинга task + лог method= в retry_unknown().

v2-fix: нормализация CRLF→LF при чтении и восстановление при записи.
(в исходнике self_learning.py были CRLF, а guard-строки собирались через '\n')

Запуск:  python scripts\apply_v3.30_A2.py
"""
import ast
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SL = ROOT / "scripts" / "self_learning.py"
SL_BAK = ROOT / "scripts" / "self_learning.py.bak_v3.29_A"


def read_source(path: Path):
    raw = path.read_bytes()
    has_bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    had_crlf = "\r\n" in text
    # Нормализуем к LF, чтобы OLD_* / NEW_* (с '\n') совпадали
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
        print(f"  ✗ GUARD: {msg}")
        print("\n  Откат не нужен — файл не изменён.")
        sys.exit(1)
    print(f"  ✓ {msg}")


def restore():
    if SL_BAK.exists():
        shutil.copy2(SL_BAK, SL)
        print(f"  ⚠️  восстановлен {SL.name} из .bak_v3.29_A")


# Все OLD_* / NEW_* — с '\n' (LF), т.к. read_source нормализует CRLF→LF.
OLD_TASK_PARSE = (
    '            task = content.split("\\n")[0].replace("Task:", "").strip()\n'
    '            if not task:\n'
    '                failed += 1\n'
    '                continue\n'
)

NEW_TASK_PARSE = (
    '            # v3.30: устойчивый парсинг — ищем строку, начинающуюся с \'Task:\'\n'
    '            task = ""\n'
    '            for line in content.split("\\n"):\n'
    '                line = line.strip()\n'
    '                if line.startswith("Task:"):\n'
    '                    task = line[len("Task:"):].strip()\n'
    '                    break\n'
    '            if not task:\n'
    '                # fallback: первая непустая строка без \'Error:\'\n'
    '                for line in content.split("\\n"):\n'
    '                    line = line.strip()\n'
    '                    if line and not line.startswith("Error:"):\n'
    '                        task = line\n'
    '                        break\n'
    '            if not task:\n'
    '                failed += 1\n'
    '                print(f"  ❌ {rec[\'id\']}: не удалось извлечь task из content")\n'
    '                continue\n'
)

OLD_NOLOG = (
    '                if not code:\n'
    '                    failed += 1\n'
    '                    print(f"  ❌ {rec[\'id\']}: нет кода ({task[:40]})")\n'
    '                    continue\n'
)

NEW_NOLOG = (
    '                if not code:\n'
    '                    failed += 1\n'
    '                    method = result.get("method", "?")\n'
    '                    print(f"  ❌ {rec[\'id\']}: нет кода (method={method}, task={task[:40]!r})")\n'
    '                    continue\n'
)


def main():
    print("=" * 70)
    print("apply_v3.30_A2.py — фикс retry_unknown() (v2, CRLF-safe)")
    print("=" * 70)

    print("\n[Guard до]")
    guard(SL.exists(), f"{SL} существует")
    guard(SL_BAK.exists(), f"бэкап {SL_BAK.name} существует")

    text, has_bom, had_crlf = read_source(SL)
    original = text
    print(f"  read: {len(text)} символов, BOM={has_bom}, CRLF={had_crlf}")

    print("\n[Guard содержимого]")
    guard("def retry_unknown(self, limit=50):" in text, "метод retry_unknown присутствует")
    guard(OLD_TASK_PARSE in text, "старый парсинг task найден (точно, LF)")
    guard(OLD_NOLOG in text, "старый лог 'нет кода' найден (точно, LF)")
    guard(NEW_TASK_PARSE not in text, "новый парсинг ещё не вставлен (не дублируем)")

    print("\n[Патч]")
    text = text.replace(OLD_TASK_PARSE, NEW_TASK_PARSE, 1)
    guard('for line in content.split("\\n"):' in text, "новый парсинг task вставлен")

    text = text.replace(OLD_NOLOG, NEW_NOLOG, 1)
    guard('method = result.get("method", "?")' in text, "лог method= вставлен")

    print("\n[Проверка]")
    try:
        ast.parse(text)
        print("  ✓ ast.parse OK")
    except SyntaxError as e:
        print(f"  ✗ SyntaxError: {e}")
        restore()
        sys.exit(1)

    write_source(SL, text, has_bom, had_crlf)
    print(f"  ✓ записан {SL.name}: {len(original)} → {len(text)} символов (CRLF={had_crlf})")

    print("\n" + "=" * 70)
    print("✅ A2 применён.")
    print("=" * 70)
    print("""
Дальше:
  python scripts\\chat.py
  > /learn retry-unknown
  > /unknown
  > /quit

Откат:
  copy scripts\\self_learning.py.bak_v3.29_A scripts\\self_learning.py
""")


if __name__ == "__main__":
    main()