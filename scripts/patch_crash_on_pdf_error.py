"""V4.10m: inbox_watcher.py — PdfReadError -> crash/.
Идемпотентно. Бэкап: scripts/inbox_watcher.py.bak.v410m
"""
import shutil
from pathlib import Path

IW = Path("scripts/inbox_watcher.py")
BAK = Path("scripts/inbox_watcher.py.bak.v410m")

OLD_INIT = '''        self.djvu_dir = self.inbox / "djvu"  # V4.10k: DJVU отдельно
        self.djvu_dir.mkdir(parents=True, exist_ok=True)'''
NEW_INIT = '''        self.djvu_dir = self.inbox / "djvu"  # V4.10k: DJVU отдельно
        self.djvu_dir.mkdir(parents=True, exist_ok=True)
        self.crash_dir = self.inbox / "crash"  # V4.10m: битые книги
        self.crash_dir.mkdir(parents=True, exist_ok=True)'''

OLD_EXCEPT = '''        except Exception as e:
            # V3.33.3: логируем traceback для отладки
            import traceback
            print(f"  ❌ Ошибка: {e}")
            print(traceback.format_exc())
            return None'''
NEW_EXCEPT = '''        except Exception as e:
            # V3.33.3: логируем traceback для отладки
            import traceback
            print(f"  ❌ Ошибка: {e}")
            print(traceback.format_exc())
            # V4.10m: битые PDF -> crash/
            try:
                err_name = type(e).__name__
                if "Pdf" in err_name or "pdf" in str(e).lower():
                    dest = self.crash_dir / path.name
                    if dest.exists():
                        import time
                        dest = self.crash_dir / f"{path.stem}_{int(time.time())}{path.suffix}"
                    shutil.move(str(path), str(dest))
                    print(f"  📦 crash: {path.name[:60]}")
            except Exception as me:
                print(f"  ⚠️ crash move error: {me}")
            return None'''

def main():
    if not IW.exists():
        print(f"FAIL: {IW} не найден")
        return 1
    src = IW.read_text(encoding="utf-8")
    applied = []

    if "self.crash_dir" not in src:
        if OLD_INIT in src:
            src = src.replace(OLD_INIT, NEW_INIT, 1)
            applied.append("1. self.crash_dir в __init__")
        else:
            applied.append("1. WARN: не нашёл self.djvu_dir в __init__")
    else:
        applied.append("1. self.crash_dir уже есть")

    if "V4.10m: битые PDF" not in src:
        if OLD_EXCEPT in src:
            src = src.replace(OLD_EXCEPT, NEW_EXCEPT, 1)
            applied.append("2. PdfReadError -> crash/")
        else:
            applied.append("2. WARN: не нашёл except в _process_file")
    else:
        applied.append("2. PdfReadError -> crash/ уже есть")

    for a in applied:
        print("  " + a)

    if any("WARN" in a for a in applied):
        print("\n⚠️ Часть не применена.")
        return 2

    if not BAK.exists():
        shutil.copy2(IW, BAK)
        print(f"\nБэкап: {BAK}")

    IW.write_text(src, encoding="utf-8")
    print(f"\nOK: {IW} обновлён (crash/)")
    print("Проверка: python -m py_compile .\\scripts\\inbox_watcher.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())