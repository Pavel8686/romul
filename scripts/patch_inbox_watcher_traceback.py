"""V3.33.3b: добавить traceback в _process_file (универсально).
Ищет 'except Exception as e:' внутри _process_file и вставляет traceback
в начало тела except. Не зависит от точного текста print.
Идемпотентно. Бэкап: scripts/inbox_watcher.py.bak.v333b
"""
import re
import shutil
from pathlib import Path

IW = Path("scripts/inbox_watcher.py")
BAK = Path("scripts/inbox_watcher.py.bak.v333b")

def main():
    if not IW.exists():
        print(f"FAIL: {IW} не найден")
        return 1
    src = IW.read_text(encoding="utf-8")

    if "traceback.format_exc()" in src:
        print("OK: traceback уже есть")
        return 0

    # Найти _process_file
    m = re.search(r"def _process_file\b.*?(?=^    def |\Z)", src, re.M | re.S)
    if not m:
        print("FAIL: не нашёл _process_file")
        return 2

    method = m.group(0)
    print(f"  _process_file: {len(method)} символов, строк {method.count(chr(10))}")

    # Найти "except Exception as e:" внутри метода
    exc_m = re.search(r"( +)except Exception as e:\n((?:\1    .*\n)+)", method)
    if not exc_m:
        print("FAIL: не нашёл 'except Exception as e:' в _process_file")
        return 3

    indent = exc_m.group(1)
    body = exc_m.group(2)
    print(f"  except найден: indent={len(indent)}, body={len(body)} символов")

    # Вставляем traceback в начало тела except
    new_body = (
        f"{indent}    import traceback\n"
        f"{indent}    print(traceback.format_exc())\n"
        + body
    )
    new_exc = f"{indent}except Exception as e:\n{new_body}"

    new_method = method[:exc_m.start()] + new_exc + method[exc_m.end():]
    src = src[:m.start()] + new_method + src[m.end():]

    if not BAK.exists():
        shutil.copy2(IW, BAK)
        print(f"Бэкап: {BAK}")

    IW.write_text(src, encoding="utf-8")
    print(f"\nOK: {IW} обновлён (traceback добавлен в _process_file)")
    print("Проверка: python -m py_compile .\\scripts\\inbox_watcher.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())