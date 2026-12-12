"""V4.13e: chat.py — убрать эмодзи из print (страховка от UnicodeEncodeError)."""
from pathlib import Path
import re

PATH = Path("scripts/chat.py")
src = PATH.read_text(encoding="utf-8")
src_lf = src.replace("\r\n", "\n")

# Заменяем эмодзи на текстовые префиксы в print(f"...")
REPLACEMENTS = [
    ('\\U0001f4be', '[SAVE]'),     # 💾
    ('\\u26a0\\ufe0f', '[WARN]'),  # ⚠️
    ('\\u274c', '[FAIL]'),         # ❌
    ('\\u2705', '[OK]'),           # ✅
    ('\\U0001f4da', '[BOOKS]'),    # 📚
    ('\\U0001f4e6', '[DJVU]'),     # 📦
    ('\\U0001f50d', '[SEARCH]'),   # 🔍
    ('\\U0001f4ca', '[STATS]'),    # 📊
    ('\\u23f3', '[WAIT]'),         # ⏳
    ('\\u21bb', '[RELOAD]'),       # ↻
]

replaced = 0
for old, new in REPLACEMENTS:
    if old in src_lf:
        n = src_lf.count(old)
        src_lf = src_lf.replace(old, new)
        print(f"OK: {old!r} -> {new!r} ({n}x)")
        replaced += n

if replaced == 0:
    print("SKIP: эмодзи не найдены (уже текстовые)")
    raise SystemExit(0)

PATH.write_text(src_lf, encoding="utf-8")
print(f"OK: {PATH} — {replaced} эмодзи заменено на текстовые")