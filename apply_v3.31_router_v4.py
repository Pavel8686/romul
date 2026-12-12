# apply_v3.31_router_v4.py
import re
from pathlib import Path

ROUTER = Path("scripts/router.py")
src = ROUTER.read_text(encoding="utf-8")

OLD = """\
        finance_hits = sum(
            1 for kw in FINANCE_KEYWORDS
            if any(kw in t for t in tokens)
        )
        coding_hits = sum(
            1 for kw in CODING_KEYWORDS
            if any(kw in t for t in tokens)
        )
"""

NEW = """\
        SHORT_ABBR = {"rsi", "macd", "ema", "sma", "atr", "adx", "cci", "obv"}

        def _match(kw):
            if kw in SHORT_ABBR:
                return kw in tokens
            return any(kw in t for t in tokens)

        finance_hits = sum(1 for kw in FINANCE_KEYWORDS if _match(kw))
        coding_hits = sum(1 for kw in CODING_KEYWORDS if _match(kw))
"""

if OLD not in src:
    print("NOT FOUND - check block in router.py")
    raise SystemExit(1)

src = src.replace(OLD, NEW)
ROUTER.write_text(src, encoding="utf-8")
print("PATCH APPLIED")