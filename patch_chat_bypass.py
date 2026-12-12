import sys, shutil, py_compile
from pathlib import Path
from datetime import datetime

F = Path(r"G:\Romul\scripts\chat.py")
BK = Path(r"G:\Romul\_backup_patch\chat_bypass_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".py")
BK.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(F, BK)
print("Backup:", BK)

src = F.read_text(encoding="utf-8-sig")

# ??????? ?????? ????? RAG
OLD_CALL = "            # V3.20: ???????? ???????\n            result = self.rag.answer(text, collections=collections, history=list(self.history))"

NEW_CALL = """            # V3.20: ???????? ???????
            # === MARKET DATA BYPASS (anti-hallucination) ===
            market_ctx = ""
            try:
                from scripts.external_sources import get_live_market_context
                market_ctx = get_live_market_context(text)
                if market_ctx:
                    print("  [??? Market Data Detected: Bypassing RAG, using live MOEX data]")
                    result = {
                        "answer": market_ctx,
                        "confidence": 1.0,
                        "citations": [{"text": "MOEX ISS Live Data", "source": "iss.moex.com"}]
                    }
                else:
                    result = self.rag.answer(text, collections=collections, history=list(self.history))
            except Exception as e:
                print(f"  [?? Market data error: {e}, falling back to RAG]")
                result = self.rag.answer(text, collections=collections, history=list(self.history))
            # ========================================================"""

if OLD_CALL in src:
    src = src.replace(OLD_CALL, NEW_CALL)
    F.write_text(src, encoding="utf-8")
    py_compile.compile(str(F), doraise=True)
    print("? OK: chat.py patched with Market Data Bypass")
else:
    print("? FAIL: Target not found. The file might have been modified differently.")
    print("Searching for 'result = self.rag.answer'...")
    for i, line in enumerate(src.split('\n')):
        if 'result = self.rag.answer' in line:
            print(f"  Line {i+1}: {line.strip()}")
