import sys, shutil, py_compile
from pathlib import Path
from datetime import datetime

F = Path(r"G:\Romul\scripts\chat.py")
BK = Path(r"G:\Romul\_backup_patch\chat_market_inject_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".py")
BK.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(F, BK)
print("Backup:", BK)

src = F.read_text(encoding="utf-8-sig")

# ???? ????? ????????: ????? ????? route = self.router.classify(text)
TARGET = '        route = self.router.classify(text)'
if TARGET not in src:
    print("FAIL: target not found in chat.py")
    sys.exit(1)

INJECTION = '''        route = self.router.classify(text)
        
        # === MARKET DATA INJECTION (anti-hallucination gate) ===
        try:
            from scripts.external_sources import get_live_market_context
            market_ctx = get_live_market_context(text)
            if market_ctx:
                text = market_ctx + text
                print("  [??? Market Data Injected: Real MOEX data prepended]")
        except Exception as e:
            pass  # Fallback to standard RAG if market module fails
        # ========================================================'''

src = src.replace(TARGET, INJECTION)
F.write_text(src, encoding="utf-8")
py_compile.compile(str(F), doraise=True)
print("? OK: chat.py patched successfully")
print(f"   Backup saved to: {BK.name}")
