import re, sys, shutil, py_compile
from pathlib import Path
from datetime import datetime

F = Path(r"G:\Romul\scripts\chat.py")
BK = Path(r"G:\Romul\_backup_patch") / ("chat_clean_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".py")
BK.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(F, BK)
print("backup:", BK.name)

src = F.read_text(encoding="utf-8-sig")

pat = re.compile(
    r"[ \t]*# === MARKET DATA INJECTION \(anti-hallucination gate\) ===.*?"
    r"[ \t]*# ={10,}[ \t]*\r?\n", re.DOTALL)
src, n = pat.subn("", src)
print("removed old injection blocks:", n)

src = src.replace("[??? Market Data Detected: Bypassing RAG, using live MOEX data]",
                  "[MARKET-BYPASS] live MOEX data, RAG skipped")
src = src.replace("[?? Market data error:", "[MARKET-BYPASS] error:")

F.write_text(src, encoding="utf-8")

gates = {}
try:
    py_compile.compile(str(F), doraise=True); gates["compile"] = True
except Exception as e:
    gates["compile"] = False; print("COMPILE FAIL:", e)

body = F.read_text(encoding="utf-8")
gates["no_text_mutation"] = "text = market_ctx + text" not in body
gates["bypass_present"] = "MARKET DATA BYPASS" in body
gates["prints_clean"] = "[??? Market Data" not in body

print("\n--- GATES ---")
for k, v in gates.items():
    print(("  OK   " if v else "  FAIL ") + k)
if not all(gates.values()):
    shutil.copy2(BK, F); print("\nROLLBACK"); sys.exit(1)
print("\nCHAT CLEANED")
