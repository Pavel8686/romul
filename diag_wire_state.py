from pathlib import Path
import re

FC = Path(r"G:\Romul\scripts\chat.py")
FA = Path(r"G:\Romul\scripts\bond_analytics.py")
FP = Path(r"G:\Romul\patch_wire_analytics.py")

c = FC.read_text(encoding="utf-8-sig")
print("patch file exists      :", FP.exists())
print("bond_analytics exists  :", FA.exists())
print("analytics wired        :", "from scripts.bond_analytics import" in c)
print("new bypass marker      :", "bond analytics:" in c)
print("rules cutoff present   :", 'market_ctx.find(' in c)
print("old bypass marker      :", "MARKET DATA BYPASS (anti-hallucination)" in c)
print("new bypass marker v2   :", "MARKET DATA BYPASS v2" in c)

if FA.exists():
    a = FA.read_text(encoding="utf-8-sig")
    print("distress header patched:", "УСЛОВНО, ТОЛЬКО ПРИ ПОЛНОМ" in a)
    print("xirr caveat patched    :", "см. сценарии дефолта" in a)

print("\nbackups (последние 6):")
for p in sorted(Path(r"G:\Romul\_backup_patch").glob("*.py"))[-6:]:
    print("  ", p.name)
