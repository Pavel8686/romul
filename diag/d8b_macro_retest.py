import _tee
import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.macro_oracle import MacroOracle, check_identities

mo = MacroOracle()
print("=" * 70)
print("D8b MACRO ORACLE RETEST")
print("=" * 70)

ok_r = 0
ok_w = 0
for i, kind in enumerate(mo.kinds()):
    t = mo.generate_task(kind=kind, seed=1000 + i)
    if mo.verify(t, "ОТВЕТ: %.6f" % t["answer"])["pass"]:
        ok_r += 1
    else:
        print("  RIGHT FAIL:", kind)
    bad = t["answer"] * 1.13 + 7.5
    if not mo.verify(t, "ОТВЕТ: %.6f" % bad)["pass"]:
        ok_w += 1
    else:
        print("  WRONG ACCEPTED:", kind)
print("RIGHT: %d/%d | WRONG rejected: %d/%d" % (ok_r, len(mo.kinds()), ok_w, len(mo.kinds())))

print("\n=== realistic ranges ===")
for k in ["inflation", "quantity_velocity"]:
    t = mo.generate_task(kind=k, seed=42)
    print("  %-18s answer=%.4f" % (k, t["answer"]))

print("\n=== number extraction ===")
cases = [("Ответ: 140", 140.0), ("Y = 100 + 20 + 15 + 5 = 140", 140.0),
         ("140,25 трлн руб.", 140.25), ("примерно 1 234,5", 1234.5),
         ("ОТВЕТ: 1 234 567,89", 1234567.89), ("не знаю", None)]
for s, exp in cases:
    got = mo.extract_number(s)
    tag = "OK" if got == exp else "MISMATCH"
    print("  %-28r -> %-14s %s" % (s, got, tag))

print("\n=== identities WITH transfers (gross T) ===")
d = {"C": 60, "I": 20, "G": 15, "X": 12, "M": 10}
d["NX"] = d["X"] - d["M"]
d["Y"] = d["C"] + d["I"] + d["G"] + d["NX"]
d["T"] = 18
d["TR"] = 6
d["Yd"] = d["Y"] - d["T"] + d["TR"]
d["S"] = d["Yd"] - d["C"]
d["E"] = 70
d["U"] = 5
d["LF"] = d["E"] + d["U"]
d["u"] = d["U"] / d["LF"] * 100
d["deficit"] = d["G"] + d["TR"] - d["T"]
print("violations:", check_identities(d))

print("\n=== identities with NET taxes (no TR) ===")
e = dict(d)
e.pop("TR")
e["T"] = 12
e["Yd"] = e["Y"] - e["T"]
e["S"] = e["Yd"] - e["C"]
e["deficit"] = e["G"] - e["T"]
print("violations:", check_identities(e))

print("\n=== broken Y (+10) ===")
b = dict(d); b["Y"] = d["Y"] + 10
print("violations:", [x[0] for x in check_identities(b)])

print("\n=== broken NX (+5) ===")
b2 = dict(d); b2["NX"] = d["NX"] + 5
print("violations:", [x[0] for x in check_identities(b2)])

print("\nD8b DONE")
