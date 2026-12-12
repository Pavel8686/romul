import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.router import Router

r = Router()
cases = ["version", "rsi", "версия", "rsing", "версия про rsi", "rsi индикатор"]
for q in cases:
    res = r.classify(q)
    print(f"{q!r:25} -> {res['category']:8} conf={res['confidence']} method={res['method']}")