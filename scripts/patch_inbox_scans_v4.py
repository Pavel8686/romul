"""V4.13h4: inbox_watcher.py — ingest вернул None (chunks 0) → scans/.

Сканы могут дать text > 50 (OCR мусор), но chunks 0. Тогда _process_file
возвращает None и файл остаётся в books/. Фикс: при result is None
(после ingest) — перемещать в scans/.
"""
from pathlib import Path
import re

PATH = Path("scripts/inbox_watcher.py")

src = PATH.read_text(encoding="utf-8", errors="replace")
src_lf = src.replace("\r\n", "\n")

# Найти `_process_file` целиком
m_process = re.search(r"(    def _process_file\([^\)]*\):.*?)(?=\n    def |\n    # =|\Z)", src_lf, re.DOTALL)
if not m_process:
    print("FAIL: не нашёл _process_file")
    raise SystemExit(1)

BODY = m_process.group(1)

# Проверить, есть ли уже обработка `else: print("[FAIL] ...") return None`
if "V4.13h4" in BODY:
    print("SKIP: V4.13h4 уже есть в _process_file")
    raise SystemExit(0)

# Найти `else:` после `if result:` (блок с `print("[FAIL] Ошибка загрузки")` и `return None`)
m = re.search(
    r"(\n            else:\s*\n\s+print\(f\"  .*?Ошибка загрузки.*?\"\)\s*\n\s+return None\s*\n)",
    BODY,
)
if not m:
    print("FAIL: не нашёл 'else: print(...Ошибка загрузки...) return None'")
    # ищем альтернативу
    for line_m in re.finditer(r"else:\s*\n[^\n]*Ошибка загрузки[^\n]*\n[^\n]*return None", BODY):
        print(f"  {line_m.group(0)!r}")
    raise SystemExit(1)

OLD = m.group(1)
NEW = '''            else:
                print(f"  ❌ Ошибка загрузки")
                # V4.13h4: ingest вернул None (chunks 0) → scans/
                try:
                    dest = self.scans / path.name
                    if dest.exists():
                        import time as _t
                        dest = self.scans / f"{path.stem}_{int(_t.time())}{path.suffix}"
                    shutil.move(str(path), str(dest))
                    print(f"  [SCAN] Перемещено в scans/: {path.name[:60]}")
                except Exception as e:
                    print(f"  [WARN] scans move error: {e}")
                return None
'''

BODY_NEW = BODY.replace(OLD, NEW, 1)
src_lf = src_lf.replace(BODY, BODY_NEW, 1)
PATH.write_text(src_lf, encoding="utf-8")
print(f"OK: {PATH} — ingest None → scans/ (V4.13h4)")