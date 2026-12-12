"""V4.13e: chat.py — убрать literal эмодзи из print (страховка от UnicodeEncodeError).

Python на Windows (cp1251) не может вывести эмодзи (💾, ⚠️, 📚, ...) в stdout.
Заменяем literal-символы на текстовые префиксы.
"""
from pathlib import Path

PATH = Path("scripts/chat.py")
src = PATH.read_text(encoding="utf-8")
src_lf = src.replace("\r\n", "\n")

# literal эмодзи (не escape-последовательности!)
REPLACEMENTS = [
    ("\U0001f4be", "[SAVE]"),      # 💾
    ("\u26a0\ufe0f", "[WARN]"),    # ⚠️
    ("\u26a0", "[WARN]"),          # ⚠ (без variation selector)
    ("\u274c", "[FAIL]"),          # ❌
    ("\u2705", "[OK]"),            # ✅
    ("\U0001f4da", "[BOOKS]"),     # 📚
    ("\U0001f4e6", "[DJVU]"),      # 📦
    ("\U0001f50d", "[SEARCH]"),    # 🔍
    ("\U0001f4ca", "[STATS]"),     # 📊
    ("\u23f3", "[WAIT]"),          # ⏳
    ("\u21bb", "[RELOAD]"),        # ↻
    ("\U0001f4dd", "[NOTE]"),      # 📝
    ("\U0001f527", "[FIX]"),       # 🔧
    ("\U0001f680", "[START]"),     # 🚀
    ("\U0001f4a1", "[IDEA]"),      # 💡
    ("\U0001f3af", "[TARGET]"),    # 🎯
    ("\U0001f4c2", "[DIR]"),       # 📂
    ("\U0001f4c4", "[FILE]"),      # 📄
    ("\U0001f512", "[LOCK]"),      # 🔒
    ("\U0001f513", "[UNLOCK]"),    # 🔓
]

replaced = 0
for old, new in REPLACEMENTS:
    if old in src_lf:
        n = src_lf.count(old)
        src_lf = src_lf.replace(old, new)
        print(f"OK: {old!r} -> {new!r} ({n}x)")
        replaced += n

if replaced == 0:
    print("SKIP: literal эмодзи не найдены — chat.py уже без эмодзи")
    raise SystemExit(0)

PATH.write_text(src_lf, encoding="utf-8")
print(f"\nOK: {PATH} — {replaced} эмодзи заменено на текстовые")