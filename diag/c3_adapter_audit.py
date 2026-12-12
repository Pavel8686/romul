try:
    import _tee
except Exception:
    pass
import hashlib
import shutil
from pathlib import Path
ROOT = Path(r"G:\Romul")
print("=" * 70)
print("C3 ADAPTER AUDIT + FINANCE ROUTING FIX")
print("=" * 70)
ad = ROOT / "adapters"
for d in sorted(ad.iterdir()):
    if not d.is_dir():
        continue
    print("")
    print("[%s]" % d.name)
    for fn in ["adapter_model.safetensors", "ewc.pt", "README.md"]:
        p = d / fn
        if p.exists():
            h = hashlib.md5(p.read_bytes()).hexdigest()[:12]
            print("  %-26s %9d B  md5=%s" % (fn, p.stat().st_size, h))
        else:
            print("  %-26s MISSING" % fn)
print("")
print("=== ewc.pt structure (coding) ===")
p = ad / "coding" / "ewc.pt"
if p.exists():
    import torch
    try:
        obj = torch.load(str(p), map_location="cpu", weights_only=True)
    except Exception:
        obj = torch.load(str(p), map_location="cpu", weights_only=False)
    print("type:", type(obj).__name__)
    if isinstance(obj, dict):
        ks = list(obj.keys())
        print("top keys:", ks[:8])
        for k in ks[:4]:
            v = obj[k]
            print("  %s -> %s" % (k, type(v).__name__))
            if isinstance(v, dict):
                sub = list(v.keys())
                lo = sum(1 for s in sub if "lora" in s.lower())
                print("     n=%d lora-named=%d" % (len(sub), lo))
                print("     sample:", sub[:2])
print("")
print("=== disable finance routing ===")
cv = ROOT / "scripts" / "core_v2.py"
lines = cv.read_bytes().decode("utf-8-sig").splitlines()
hit = False
for i, ln in enumerate(lines):
    s = ln.strip()
    if s.startswith('if category == "finance"') and "romul-finance" in s:
        if "and False" in s:
            print("already disabled at line %d" % (i + 1))
            hit = True
            break
        ind = ln[:len(ln) - len(ln.lstrip())]
        lines[i] = ind + 'if category == "finance" and False:  # C3: 125M core off'
        hit = True
        print("disabled at line %d" % (i + 1))
        break
if hit:
    txt = "\n".join(lines) + "\n"
    compile(txt, str(cv), "exec")
    shutil.copy(cv, str(cv) + ".bak.c3")
    cv.write_text(txt, encoding="utf-8")
    print("saved:", cv.stat().st_size, "bytes")
    for ln in cv.read_text(encoding="utf-8").splitlines():
        if 'category == "finance"' in ln:
            print("  now:", ln.strip())
else:
    print("WARN: routing line not found")
print("")
print("C3 DONE")
