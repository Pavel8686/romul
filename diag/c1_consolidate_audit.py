try:
    import _tee
except Exception:
    pass
import json
from pathlib import Path
from collections import Counter
import importlib.metadata as md
ROOT = Path(r"G:\Romul")
print("=" * 70)
print("C1 CONSOLIDATION AUDIT (static, nothing loaded)")
print("=" * 70)
cv = ROOT / "scripts" / "core_v2.py"
lines = cv.read_bytes().decode("utf-8-sig").splitlines()
start = None
for i, ln in enumerate(lines):
    if ln.lstrip().startswith("def consolidate("):
        start = i
        break
if start is None:
    print("consolidate() NOT FOUND")
else:
    base = len(lines[start]) - len(lines[start].lstrip())
    end = len(lines)
    for j in range(start + 1, len(lines)):
        ln = lines[j]
        if not ln.strip():
            continue
        cur = len(ln) - len(ln.lstrip())
        if cur <= base and ln.lstrip().startswith(("def ", "class ", "@")):
            end = j
            break
    print("consolidate: lines %d..%d" % (start + 1, end))
    for j in range(start, end):
        print("%4d: %s" % (j + 1, lines[j]))
print("")
print("=== base model / trainer markers in core_v2 ===")
txt = cv.read_bytes().decode("utf-8-sig")
for k in ["rugpt3small", "merge_and_unload", "llama", "gguf",
          "AdapterTrainer", "unsloth", "LlamaForCausalLM",
          "shutil.rmtree", "answer", "EWC"]:
    print("  %-20s %d" % (k, txt.count(k)))
print("")
print("=== training-related modules ===")
sc = ROOT / "scripts"
for nm in ["adapter_trainer.py", "ewc.py", "temp_adapter.py",
           "lora_trainer.py", "consolidate.py"]:
    p = sc / nm
    print("  %-22s exists=%s" % (nm, p.exists()))
print("")
print("=== packages ===")
for pkg in ["torch", "transformers", "peft", "trl", "unsloth",
            "datasets", "accelerate", "bitsandbytes",
            "llama-cpp-python"]:
    try:
        print("  %-20s %s" % (pkg, md.version(pkg)))
    except Exception:
        print("  %-20s NOT INSTALLED" % pkg)
print("")
print("=== adapters dir ===")
ad = ROOT / "adapters"
if ad.exists():
    for p in sorted(ad.iterdir()):
        n = ""
        if p.is_dir():
            n = " (%d files)" % len(list(p.iterdir()))
        print("  %-40s%s" % (p.name, n))
print("")
print("=== GGUF files ===")
for p in ROOT.rglob("*.gguf"):
    if "romul-env" in str(p):
        continue
    print("  %-60s %.0f MB" % (str(p), p.stat().st_size / 2**20))
print("")
print("=== training data readiness (replay) ===")
rp = ROOT / "data" / "replay_buffer.jsonl"
items = []
if rp.exists():
    for line in rp.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line:
            try:
                items.append(json.loads(line))
            except Exception:
                pass
print("total traces:", len(items))
for cat in ["coding", "finance"]:
    sub = [x for x in items if x.get("category") == cat]
    ver = [x for x in sub if x.get("verified") is True]
    ans = [x for x in ver if str(x.get("answer", "")).strip()]
    print("  %-8s all=%d verified=%d with_answer=%d"
          % (cat, len(sub), len(ver), len(ans)))
    if ans:
        ln = [len(str(x.get("answer", ""))) for x in ans]
        print("           answer len: min=%d avg=%d max=%d"
              % (min(ln), sum(ln) // len(ln), max(ln)))
print("")
print("C1 DONE")
