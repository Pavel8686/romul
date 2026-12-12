import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
for d in [ROOT, ROOT / "scripts", ROOT / "diag"]:
    if str(d) not in sys.path:
        sys.path.insert(0, str(d))
try:
    import _tee
    print("FOUND:", _tee.__file__)
    p = Path(_tee.__file__)
    print("size:", p.stat().st_size)
    print("first 15 lines:")
    for ln in p.read_text(encoding="utf-8").splitlines()[:15]:
        print("   ", ln)
except Exception as e:
    print("NOT FOUND:", type(e).__name__, e)
