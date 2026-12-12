try:
    import _tee
except Exception as e:
    print("WARNING: _tee not loaded:", e)
import sys, os, hashlib, platform, shutil
from pathlib import Path
from datetime import datetime
import importlib.metadata as md

ROOT = Path(r"G:\Romul")

KEY = []
KEY.append("vector_store.py")
KEY.append("embedder.py")
KEY.append("rag.py")
KEY.append("active_rag.py")
KEY.append("router.py")
KEY.append("sandbox.py")
KEY.append("test_generator.py")
KEY.append("code_generator.py")
KEY.append("replay_buffer.py")
KEY.append("core_v2.py")
KEY.append("evolution_engine.py")
KEY.append("generator_verifier.py")
KEY.append("llm_instruct.py")
KEY.append("chat.py")
KEY.append("episodic_memory.py")
KEY.append("request_queue.py")
KEY.append("meta_critic.py")
KEY.append("critic.py")

SKIP = ("romul-env", "site-packages", "__pycache__", ".git", "Lib", "Include")

def md5(p):
    try:
        return hashlib.md5(p.read_bytes()).hexdigest()[:10]
    except Exception:
        return "ERR"

print("=" * 70)
print("D1 INVENTORY")
print("=" * 70)
print("python:", sys.version.split()[0])
print("exe:", sys.executable)
print("platform:", platform.platform())
print("cwd:", os.getcwd())
print("ROOT exists:", ROOT.exists(), "| .git:", (ROOT / ".git").exists())
for d in ["C:\\", "G:\\"]:
    try:
        t, u, f = shutil.disk_usage(d)
        print("disk %s free %.1f / %.1f GiB" % (d, f / 2**30, t / 2**30))
    except Exception as e:
        print("disk", d, "ERR", e)

print("\n--- KEY MODULE COPIES ---")
for name in KEY:
    hits = []
    for p in ROOT.rglob(name):
        if any(s in p.parts for s in SKIP):
            continue
        hits.append(p)
    print("\n%s : %d copies" % (name, len(hits)))
    for p in sorted(hits, key=lambda x: str(x)):
        st = p.stat()
        mt = datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M")
        print("   %-60s %8dB md5=%s %s" % (str(p), st.st_size, md5(p), mt))

print("\n--- SCRIPTS CENSUS ---")
sc = ROOT / "scripts"
if sc.exists():
    files = [p for p in sc.iterdir() if p.is_file()]
    py = [p for p in files if p.suffix == ".py"]
    pre = ("patch_", "_patch", "_write", "apply_", "fix_", "_create")
    patch = [p for p in py if p.name.startswith(pre)]
    bak = [p for p in files if ".bak" in p.name]
    tot = sum(p.stat().st_size for p in py)
    msg = "files=%d py=%d patchers=%d backups=%d py_bytes=%d"
    print(msg % (len(files), len(py), len(patch), len(bak), tot))
    print("patcher names (first 40):")
    for p in sorted(patch)[:40]:
        print("   ", p.name)

print("\n--- WHO READS CONFIG / LOGGING / HARDCODES PATHS ---")
pats = {}
pats["config.yaml"] = 0
pats["yaml.safe_load"] = 0
pats["import yaml"] = 0
pats["import logging"] = 0
pats["replay_buffer_size"] = 0
pats["hybrid_alpha"] = 0
pats["Path(\"data"] = 0
pats["_ROOT = r"] = 0
pats["min_chunks"] = 0
pats["full_text"] = 0
readers = []
if sc.exists():
    for p in sc.glob("*.py"):
        t = p.read_text(encoding="utf-8", errors="replace")
        for k in pats:
            if k in t:
                pats[k] += 1
        if "config.yaml" in t or "yaml.safe_load" in t:
            readers.append(p.name)
for k, v in pats.items():
    print("  %-22s in %d files" % (k, v))
print("  files reading config:", readers)

print("\n--- DATA / MODEL DIRS ---")
subs = []
subs.append("data")
subs.append("data/vector_db")
subs.append("data/vector_db_384_backup")
subs.append("data/knowledge_tree")
subs.append("models")
subs.append("models/v4.21")
subs.append("adapters")
subs.append("tests")
subs.append("legacy")
subs.append("core")
for sub in subs:
    p = ROOT / sub
    n = ""
    if p.exists() and p.is_dir():
        try:
            n = " (%d entries)" % len(list(p.iterdir()))
        except Exception:
            pass
    print("  %-32s exists=%s%s" % (sub, p.exists(), n))

print("\n--- MEMORY FILES ANYWHERE ---")
mnames = []
mnames.append("replay_buffer.jsonl")
mnames.append("episodic_memory.jsonl")
mnames.append("request_queue.jsonl")
mnames.append("core_state.json")
mnames.append("coding.json")
mnames.append("finance.json")
mnames.append("identity.json")
for name in mnames:
    for p in ROOT.rglob(name):
        if any(s in p.parts for s in SKIP):
            continue
        print("   %-60s %dB" % (str(p), p.stat().st_size))

print("\n--- PACKAGE VERSIONS ---")
pkgs = []
pkgs.append("chromadb")
pkgs.append("sentence-transformers")
pkgs.append("torch")
pkgs.append("transformers")
pkgs.append("peft")
pkgs.append("llama-cpp-python")
pkgs.append("pytest")
pkgs.append("rank-bm25")
pkgs.append("pymorphy3")
pkgs.append("numpy")
pkgs.append("pandas")
pkgs.append("xgboost")
pkgs.append("statsmodels")
pkgs.append("requests")
pkgs.append("pyyaml")
pkgs.append("hypothesis")
for pkg in pkgs:
    try:
        print("  %-24s %s" % (pkg, md.version(pkg)))
    except Exception:
        print("  %-24s NOT INSTALLED" % pkg)

print("\n--- config.yaml RAW ---")
cfg = ROOT / "config.yaml"
found = None
if cfg.exists():
    found = cfg
else:
    for q in ROOT.rglob("config.yaml"):
        if any(s in q.parts for s in SKIP):
            continue
        found = q
        break
if found:
    print("###", found)
    print(found.read_text(encoding="utf-8", errors="replace"))
else:
    print("config.yaml not found")

print("\n--- identity.json ---")
p = ROOT / "core" / "identity.json"
if p.exists():
    print(p.read_text(encoding="utf-8", errors="replace")[:1200])
else:
    print("identity.json not found")
print("\nD1 DONE")
