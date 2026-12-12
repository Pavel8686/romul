# apply_v3.31_router.py
# Патч для V3.31.1: добавляет finance-ключевики в Router
import re
from pathlib import Path

ROUTER_PATH = Path("scripts/router.py")
content = ROUTER_PATH.read_text(encoding="utf-8")

# Слова, которые нужно добавить
NEW_KEYWORDS = [
    "форекс", "forex",
    "bollinger", "атr", "atr",
    "ema", "sma",
    "adx", "cci", "obv",
    "трейдинг", "дивиденд", "волатильн",
]

# Находим блок FINANCE_KEYWORDS = [...] и добавляем недостающие
pattern = r"(FINANCE_KEYWORDS\s*=\s*\[)(.*?)(\])"

def replacer(match):
    prefix, body, suffix = match.groups()
    existing = body
    to_add = []
    for kw in NEW_KEYWORDS:
        # проверяем, нет ли уже такого ключевика (в кавычках)
        if f'"{kw}"' not in existing and f"'{kw}'" not in existing:
            to_add.append(f'    "{kw}",')
    if to_add:
        # вставляем перед закрывающей скобкой
        new_body = existing.rstrip()
        if not new_body.endswith(","):
            new_body += ","
        new_body += "\n" + "\n".join(to_add) + "\n"
        return prefix + new_body + suffix
    return match.group(0)

new_content, count = re.subn(pattern, replacer, content, flags=re.DOTALL)

if count == 0:
    print("❌ Не нашёл FINANCE_KEYWORDS в router.py. Проверь вручную.")
elif new_content == content:
    print("ℹ️ Все ключевики уже есть. Ничего не менял.")
else:
    ROUTER_PATH.write_text(new_content, encoding="utf-8")
    print(f"✅ Патч применён. Добавлены ключевики: {NEW_KEYWORDS}")