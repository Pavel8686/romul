"""V4.10c: knowledge_reader.py — DJVU → PDF через ddjvu.exe.
Идемпотентно. Бэкап: scripts/knowledge_reader.py.bak.v410c
"""
import shutil
from pathlib import Path

KR = Path("scripts/knowledge_reader.py")
BAK = Path("scripts/knowledge_reader.py.bak.v410c")

OLD = '''        elif suffix == ".djvu":
            raise NotImplementedError("DJVU пока не поддержан (нужен djvulibre).")
'''

NEW = '''        elif suffix == ".djvu":
            # V4.10c: DJVU → PDF через ddjvu.exe
            import subprocess, tempfile
            DDJVU = r"C:\\Program Files (x86)\\DjVuLibre\\ddjvu.exe"
            if not Path(DDJVU).exists():
                DDJVU = "ddjvu"
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tf:
                pdf_path = Path(tf.name)
            try:
                subprocess.run(
                    [DDJVU, "-format=pdf", str(path), str(pdf_path)],
                    check=True, capture_output=True, timeout=600,
                )
                return self.read_pdf(pdf_path)
            except Exception as e:
                raise NotImplementedError(f"DJVU: {type(e).__name__}: {e}")
            finally:
                try:
                    pdf_path.unlink(missing_ok=True)
                except Exception:
                    pass
'''

def main():
    if not KR.exists():
        print(f"FAIL: {KR} не найден")
        return 1
    src = KR.read_text(encoding="utf-8")
    if "V4.10c: DJVU" in src:
        print("OK: V4.10c уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл 'elif suffix == \".djvu\":' + raise")
        return 2
    if not BAK.exists():
        shutil.copy2(KR, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    KR.write_text(src, encoding="utf-8")
    print(f"OK: {KR} обновлён (DJVU → PDF)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())