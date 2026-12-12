import sys, shutil, py_compile
from pathlib import Path
from datetime import datetime

F = Path(r"G:\Romul\scripts\chat.py")
BK = Path(r"G:\Romul\_backup_patch\chat_market_fix_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".py")
BK.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(F, BK)
print("Backup:", BK)

src = F.read_text(encoding="utf-8-sig")

# ??? 1: ??????? ?????? ???????? (??????? ?????? BM25)
OLD_INJECT = '''        # === MARKET DATA INJECTION (anti-hallucination gate) ===
        try:
            from scripts.external_sources import get_live_market_context
            market_ctx = get_live_market_context(text)
            if market_ctx:
                text = market_ctx + text
                print("  [??? Market Data Injected: Real MOEX data prepended]")
        except Exception as e:
            pass  # Fallback to standard RAG
        # ========================================================'''

if OLD_INJECT in src:
    src = src.replace(OLD_INJECT, "")
    print("? Removed old injection (that broke BM25)")
else:
    print("?? Old injection not found, assuming already removed")

# ??? 2: ????????? ????? ???????? ????? RAG, ?? ????? ???????
# ??????? ????? ????? print(f"Romul: {result['answer']}")
TARGET = '                print(f"Romul: {result[\'answer\']}")'
if TARGET not in src:
    print("? FAIL: target not found")
    sys.exit(1)

NEW_INJECT = '''                # === MARKET DATA INJECTION v2 (after RAG, before output) ===
                try:
                    from scripts.external_sources import get_live_market_context
                    market_ctx = get_live_market_context(text)
                    if market_ctx:
                        # ???????????? ?????, ???????? ???????? ??????
                        original_answer = result['answer']
                        result['answer'] = market_ctx + "\\n\\n" + original_answer
                        print("  [??? Market Data Injected: Real MOEX data added to response]")
                except Exception as e:
                    pass  # Fallback to original answer
                # ========================================================
'''

src = src.replace(TARGET, NEW_INJECT + TARGET)
F.write_text(src, encoding="utf-8")
py_compile.compile(str(F), doraise=True)
print("? OK: chat.py patched with correct injection point")
