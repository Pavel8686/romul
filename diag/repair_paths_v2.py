"""Ремонт半-применённых патчей: тело ReplayBuffer.path и EvolutionEngine.tree_dir."""
from pathlib import Path
import sys
import inspect

ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))


def load(p):
    raw = p.read_bytes()
    crlf = b"\r\n" in raw
    return raw.decode("utf-8-sig").splitlines(), crlf


def save(p, lines):
    text = "\n".join(lines) + "\n"
    compile(text, str(p), "exec")
    p.write_text(text, encoding="utf-8")


# ---------- replay_buffer ----------
rb = ROOT / "scripts" / "replay_buffer.py"
lines, crlf = load(rb)
print("replay_buffer CRLF:", crlf)
hit = False
for i, ln in enumerate(lines):
    if ln.strip() == "self.path = Path(path)":
        ind = ln[:len(ln) - len(ln.lstrip())]
        lines[i:i + 1] = [
            ind + "self.path = Path(path) if path else (",
            ind + "    Path(__file__).resolve().parent.parent",
            ind + '    / "data" / "replay_buffer.jsonl")',
        ]
        hit = True
        print("  body fixed at line", i + 1)
        break
if not hit:
    print("  body: already fixed / pattern absent")
for i, ln in enumerate(lines):
    if "def __init__" in ln and "max_size" in ln:
        if "path=None" not in ln:
            lines[i] = ln.replace('path="data/replay_buffer.jsonl"', "path=None")
            print("  signature fixed")
        else:
            print("  signature: already None")
        break
save(rb, lines)
print("  saved:", rb.stat().st_size, "bytes")

# ---------- evolution_engine ----------
ee = ROOT / "scripts" / "evolution_engine.py"
lines, crlf = load(ee)
print("\nevolution_engine CRLF:", crlf)
hit = False
for i, ln in enumerate(lines):
    if ln.strip() == "self.tree_dir = tree_dir":
        ind = ln[:len(ln) - len(ln.lstrip())]
        lines[i:i + 1] = [
            ind + "self.tree_dir = tree_dir or os.path.join(",
            ind + '    _ROOT, "data", "knowledge_tree")',
        ]
        hit = True
        print("  body fixed at line", i + 1)
        break
if not hit:
    print("  body: already fixed / pattern absent")
for i, ln in enumerate(lines):
    if "tree_dir" in ln and "def __init__" not in ln and "=" in ln:
        if 'tree_dir: str = "data/knowledge_tree"' in ln:
            lines[i] = ln.replace('tree_dir: str = "data/knowledge_tree"',
                                  "tree_dir: str = None")
            print("  signature fixed")
            break
save(ee, lines)
print("  saved:", ee.stat().st_size, "bytes")

# ---------- ПРОВЕРКА РЕЗУЛЬТАТА ----------
print("\n--- verification ---")
from scripts.replay_buffer import ReplayBuffer
r = ReplayBuffer()
print("ReplayBuffer.path:", r.path.resolve())
print("exists:", r.path.exists(), "| stats:", r.stats())

from scripts.evolution_engine import EvolutionEngine
src = inspect.getsource(EvolutionEngine.__init__)
ok = "self.tree_dir = tree_dir or" in src
print("tree_dir anchored:", ok)
for ln in src.splitlines():
    if "tree_dir" in ln:
        print("   ", ln.strip())
print("\nREPAIR DONE")
