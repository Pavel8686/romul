"""D11: диагностика CWD-бага + единая точка разрешения путей."""
import os
import sys
import inspect
from pathlib import Path

ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
SKIP = ("romul-env", "site-packages", "__pycache__", ".git", "models")

print("=" * 70)
print("D11 PATH DIAGNOSTIC + FIX")
print("=" * 70)
print("CWD:", os.getcwd())

print("\n--- stray memory files ---")
names = ["replay_buffer.jsonl", "request_queue.jsonl",
         "episodic_memory.jsonl", "coding.json", "finance.json"]
for nm in names:
    for p in ROOT.rglob(nm):
        if any(s in p.parts for s in SKIP):
            continue
        print("  %-72s %8dB" % (str(p), p.stat().st_size))

print("\n--- stray knowledge_tree dirs ---")
for p in ROOT.rglob("knowledge_tree"):
    if any(s in p.parts for s in SKIP):
        continue
    if p.is_dir():
        print("  ", p)

# ---------- romul_paths.py ----------
rp = ROOT / "scripts" / "romul_paths.py"
rp.write_text(
    '"""Единая точка разрешения путей Romul. Не зависит от CWD."""\n'
    "from pathlib import Path\n\n"
    "ROOT = Path(__file__).resolve().parent.parent\n"
    "DATA = ROOT / \"data\"\n\n\n"
    "def data_path(*parts):\n"
    "    p = DATA.joinpath(*parts)\n"
    "    p.parent.mkdir(parents=True, exist_ok=True)\n"
    "    return p\n\n\n"
    "def root_path(*parts):\n"
    "    return ROOT.joinpath(*parts)\n",
    encoding="utf-8")
print("\ncreated:", rp)

# ---------- evolution_engine: tree_dir ----------
ee = ROOT / "scripts" / "evolution_engine.py"
t = ee.read_bytes().decode("utf-8-sig")
n = 0
if '"data/knowledge_tree"' in t:
    t = t.replace('tree_dir: str = "data/knowledge_tree"',
                  "tree_dir: str = None", 1)
    n += 1
old_assign = "        self.tree_dir = tree_dir\n"
new_assign = ("        self.tree_dir = tree_dir or os.path.join(\n"
              "            _ROOT, \"data\", \"knowledge_tree\")\n")
if old_assign in t:
    t = t.replace(old_assign, new_assign, 1)
    n += 1
if n:
    compile(t, str(ee), "exec")
    ee.write_text(t, encoding="utf-8")
print("evolution_engine tree_dir fixes:", n)

# ---------- replay_buffer: path ----------
rb = ROOT / "scripts" / "replay_buffer.py"
t2 = rb.read_bytes().decode("utf-8-sig")
m = 0
if 'path="data/replay_buffer.jsonl"' in t2:
    t2 = t2.replace('path="data/replay_buffer.jsonl"', "path=None", 1)
    m += 1
old_p = "        self.path = Path(path)\n"
new_p = ("        self.path = Path(path) if path else (\n"
         "            Path(__file__).resolve().parent.parent\n"
         "            / \"data\" / \"replay_buffer.jsonl\")\n")
if old_p in t2:
    t2 = t2.replace(old_p, new_p, 1)
    m += 1
if m:
    compile(t2, str(rb), "exec")
    rb.write_text(t2, encoding="utf-8")
print("replay_buffer path fixes:", m)

# ---------- что осталось непропатченным ----------
print("\n--- RequestQueue.__init__ (для следующего патча) ---")
try:
    from scripts.request_queue import RequestQueue
    print(inspect.getsource(RequestQueue.__init__))
except Exception as e:
    print("ERR", type(e).__name__, e)

print("\n--- EpisodicMemory.__init__ ---")
try:
    from scripts.episodic_memory import EpisodicMemory
    print(inspect.getsource(EpisodicMemory.__init__))
except Exception as e:
    print("ERR", type(e).__name__, e)

print("\n--- resolved paths AFTER fix ---")
from scripts.replay_buffer import ReplayBuffer
print("ReplayBuffer.path:", ReplayBuffer().path.resolve())
from scripts.evolution_engine import EvolutionEngine
print("tree_dir default:",
      inspect.signature(EvolutionEngine.__init__).parameters["tree_dir"].default)
print("\nD11 DONE")
