import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.router import FINANCE_KEYWORDS, CODING_KEYWORDS, Router  # noqa: E402

text = "version"
print("finance hits:", [k for k in FINANCE_KEYWORDS if k in text])
print("coding hits: ", [k for k in CODING_KEYWORDS if k in text])

r = Router()
print("classify:", r.classify(text))