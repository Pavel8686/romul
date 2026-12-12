"""V3.33.3: патч inbox_watcher.py.
1. state["processed"].append — только если result is not None.
2. _save_state() в try/except, после каждого файла.
3. except в _process_file — логировать traceback.
Идемпотентно. Бэкап: scripts/inbox_watcher.py.bak.v333
"""
import shutil
from pathlib import Path

IW = Path("scripts/inbox_watcher.py")
BAK = Path("scripts/inbox_watcher.py.bak.v333")

# 1. scan(): state append только при result, save после каждого
OLD_SCAN = '''                results.append(result)
                self.state["processed"].append(path.name)
            print()

        self._save_state()
'''

NEW_SCAN = '''                results.append(result)
                # V3.33.3: в state — только если файл реально обработан
                if result is not None:
                    self.state["processed"].append(path.name)
                # V3.33.3: сохраняем state после каждого файла (атомарность)
                try:
                    self._save_state()
                except Exception as e:
                    print(f"  ⚠️ _save_state error: {e}")
            print()
'''

# 2. _process_file: except -> traceback
OLD_EXCEPT = '''            else:
                print(f"  ❌ Ошибка загрузки")
                return None
        except Exception as e:
            print(f"  ❌ Ошибка: {e}")
            return None
'''

NEW_EXCEPT = '''            else:
                print(f"  ❌ Ошибка загрузки")
                return None
        except Exception as e:
            # V3.33.3: логируем traceback для отладки
            import traceback
            print(f"  ❌ Ошибка: {e}")
            print(traceback.format_exc())
            return None
'''

def main():
    if not IW.exists():
        print(f"FAIL: {IW} не найден")
        return 1
    src = IW.read_text(encoding="utf-8")

    if "V3.33.3" in src and "traceback" in src:
        print("OK: патч V3.33.3 уже применён")
        return 0

    applied = []
    if OLD_SCAN in src:
        src = src.replace(OLD_SCAN, NEW_SCAN, 1)
        applied.append("1. scan: state append только при result, save после каждого")
    else:
        print("WARN: не нашёл OLD_SCAN — scan не изменён")
        print("Пришли: Get-Content .\\scripts\\inbox_watcher.py | Select-Object -Skip 100 -First 20")

    if OLD_EXCEPT in src:
        src = src.replace(OLD_EXCEPT, NEW_EXCEPT, 1)
        applied.append("2. _process_file: traceback в except")
    else:
        print("WARN: не нашёл OLD_EXCEPT — _process_file не изменён")
        print("Пришли: Get-Content .\\scripts\\inbox_watcher.py | Select-Object -Skip 180 -First 20")

    if not applied:
        print("FAIL: ни один патч не применён")
        return 2

    if not BAK.exists():
        shutil.copy2(IW, BAK)
        print(f"Бэкап: {BAK}")

    IW.write_text(src, encoding="utf-8")
    for a in applied:
        print(f"  {a}")
    print(f"\nOK: {IW} обновлён")
    print("Проверка: python -m py_compile .\\scripts\\inbox_watcher.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())