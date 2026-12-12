try:
    import _tee
except Exception:
    pass
import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
rq_path = ROOT / "scripts" / "request_queue.py"
print("=" * 70)
print("CPU-2 REQUEST_QUEUE.PY INSPECTION")
print("=" * 70)
if rq_path.exists():
    print(f"File found: {rq_path}")
    print(f"Size: {rq_path.stat().st_size} bytes\n")
    content = rq_path.read_text(encoding="utf-8-sig")
    lines = content.splitlines()
    for i, ln in enumerate(lines[:80]):
        print(f"{i+1:4d}: {ln}")
    if len(lines) > 80:
        print("... (truncated)")
else:
    print("FILE NOT FOUND: scripts/request_queue.py")
print("=" * 70)
