from pathlib import Path
import shutil
p = Path(r"G:\Romul\scripts\eval_student.py")
src = p.read_text(encoding="utf-8-sig")
if "_HERE = Path(__file__).resolve().parent" in src:
    print("already patched")
    raise SystemExit(0)
old = """ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))"""
new = """_HERE = Path(__file__).resolve().parent
if (_HERE / "scripts").is_dir():
    ROOT = _HERE
elif (_HERE.parent / "scripts").is_dir():
    ROOT = _HERE.parent
else:
    ROOT = _HERE
for _p in (str(ROOT), str(ROOT / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)"""
if old not in src:
    print("ABORT: root marker not found")
    raise SystemExit(2)
src = src.replace(old, new, 1)
compile(src, str(p), "exec")
p.write_text(src, encoding="utf-8")
print("patched:", p)
for d in [Path(r"G:\Romul\deploy_h100"), Path(r"G:\Romul\deploy_32b")]:
    if d.exists():
        shutil.copy2(p, d / "eval_student.py")
        print("copied to:", d)
print("OK")
