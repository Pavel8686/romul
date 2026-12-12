"""V4.10m: inbox_watcher.py — PdfReadError -> crash/ (точный OLD).
Идемпотентно. Бэкап: scripts/inbox_watcher.py.bak.v410m2
"""
import shutil
from pathlib import Path

IW = Path("scripts/inbox_watcher.py")
BAK = Path("scripts/inbox_watcher.py.bak.v410m2")

OLD = '''        except Exception as e:
            import traceback
            print(traceback.format_exc())
            print(f"  ❌ Ошибка: {e}")
            return None'''

NEW = '''        except Exception as e:
            import traceback
            print(traceback.format_exc())
            print(f"  ❌ Ошибка: {e}")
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
    if "V4.10m: битые PDF" in src:
        print("OK: V4.10m уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл точный OLD")
        print("Пришли: Get-Content .\\scripts\\inbox_watcher.py | Select-Object -Skip 252 -First 8")
        return 2
    if not BAK.exists():
        shutil.copy2(IW, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    IW.write_text(src, encoding="utf-8")
    print(f"OK: {IW} обновлён (PdfReadError -> crash/)")
    print("Проверка: python -m py_compile .\\scripts\\inbox_watcher.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())