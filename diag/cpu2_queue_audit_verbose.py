try:
    import _tee
except Exception:
    pass
import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

print("=" * 70)
print("CPU-2 VERBOSE QUEUE AUDIT")
print("=" * 70)

files_to_check = [
    ROOT / "scripts" / "evolution_engine.py",
    ROOT / "scripts" / "core_v2.py",
]

for fpath in files_to_check:
    if not fpath.exists():
        print(f"\n{fpath.name}: NOT FOUND")
        continue
    
    print(f"\n{'='*70}")
    print(f"FILE: {fpath.name}")
    print(f"{'='*70}")
    
    lines = fpath.read_text(encoding="utf-8-sig").splitlines()
    
    found_lines = []
    for i, ln in enumerate(lines):
        lower_ln = ln.lower()
        if "queue" in lower_ln or "request" in lower_ln:
            found_lines.append((i + 1, ln))
    
    if not found_lines:
        print("No 'queue' or 'request' mentions found.")
        continue
    
    print(f"\nTotal mentions: {len(found_lines)}\n")
    
    for line_num, line_text in found_lines:
        print(f"Line {line_num:4d}: {line_text}")
        # Покажем 2 строки после для контекста
        if line_num < len(lines):
            print(f"         +1: {lines[line_num]}")
        if line_num + 1 < len(lines):
            print(f"         +2: {lines[line_num + 1]}")
        print()

print("=" * 70)
print("AUDIT COMPLETE")
print("=" * 70)
