# apply_v3.31_router_v3.py
# V3.31.1: добавляет finance-ключевики в FINANCE_KEYWORDS (set).
import re
from pathlib import Path

ROUTER = Path("scripts/router.py")
src = ROUTER.read_text(encoding="utf-8")

NEW = [
    "форекс", "forex",
    "bollinger", "atr",
    "ema", "sma",
    "adx", "cci", "obv",
    "трейдинг", "дивиденд", "волатильн",
]

# FINANCE_KEYWORDS = { ... }  (жадно до первой '}')
pat = re.compile(r"(FINANCE_KEYWORDS\s*=\s*\{)(.*?)(\})", re.DOTALL)
m = pat.search(src)
if not m:
    print("❌ FINANCE_KEYWORDS (set) не найден")
    raise SystemExit(1)

prefix, body, suffix = m.group(1), m.group(2), m.group(3)

to_add = []
for kw in NEW:
    if f'"{kw}"' not in body and f"'{kw}'" not in body:
        to_add.append(f'    "{kw}",')

if not to_add:
    print("ℹ️ Все ключевики уже есть")
    raise SystemExit(0)

new_body = body.rstrip()
if not new_body.endswith(","):
    new_body += ","
new_body += "\n    # v3.31.1: forex/indicators\n" + "\n".join(to_add) + "\n"

new_src = src[:m.start()] + prefix + new_body + suffix + src[m.end():]
ROUTER.write_text(new_src, encoding="utf-8")

added = [x.strip('", ') for x in to_add]
print(f"✅ Патч применён. Добавлено {len(added)} ключевиков:")
for a in added:
    print("   •", a)