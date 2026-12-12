import _tee
import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.macro_oracle import MacroOracle, check_identities

mo = MacroOracle()
print("=" * 70)
print("D8 MACRO ORACLE TEST")
print("=" * 70)
print("kinds:", len(mo.kinds()))

print("\n=== RIGHT answers (expect all pass) ===")
ok_right = 0
for i, kind in enumerate(mo.kinds()):
    t = mo.generate_task(kind=kind, seed=1000 + i)
    resp = "Ответ: %.6f" % t["answer"]
    v = mo.verify(t, resp)
    if v["pass"]:
        ok_right += 1
        print("  %-22s PASS  exp=%.4f" % (kind, v["expected"]))
    else:
        print("  %-22s FAIL  %s" % (kind, v["reason"]))
print("RIGHT: %d/%d" % (ok_right, len(mo.kinds())))

print("\n=== WRONG answers (expect all reject) ===")
ok_wrong = 0
for i, kind in enumerate(mo.kinds()):
    t = mo.generate_task(kind=kind, seed=2000 + i)
    bad = t["answer"] * 1.13 + 7.5
    v = mo.verify(t, "Ответ: %.6f" % bad)
    if not v["pass"]:
        ok_wrong += 1
        print("  %-22s rejected (good)" % kind)
    else:
        print("  %-22s ACCEPTED (BAD)" % kind)
print("WRONG rejected: %d/%d" % (ok_wrong, len(mo.kinds())))

print("\n=== number extraction ===")
for s in ["Ответ: 140", "Y = 100 + 20 + 15 + 5 = 140",
          "140,25 трлн руб.", "примерно 1 234,5", "не знаю"]:
    print("  %-32r -> %s" % (s, mo.extract_number(s)))

print("\n=== identities: consistent data ===")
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
d["deficit"] = d["G"] - d["T"]
print("violations:", check_identities(d))

print("\n=== identities: broken Y (+10) ===")
bad = dict(d)
bad["Y"] = d["Y"] + 10
print("violations:", check_identities(bad))

print("\n=== identities: broken sectoral NX ===")
bad2 = dict(d)
bad2["NX"] = d["NX"] + 5
print("violations:", check_identities(bad2))

print("\n=== task payload roundtrip ===")
t = mo.generate_task(kind="gdp_expenditure", seed=7)
p = mo.parse_task(t["text"])
print("parsed kind:", p.get("kind"), "| answer:", p.get("answer"))
print("no marker ->", mo.parse_task("просто текст про инфляцию"))

print("\nD8 DONE")
