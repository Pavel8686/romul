import sys
from pathlib import Path
R = Path(r"G:\Romul"); sys.path.insert(0, str(R))
from scripts.replay_buffer import ReplayBuffer
rb = ReplayBuffer()
for cat in ("finance","coding"):
    pool=[x for x in rb.items if x.get("category")==cat]
    q=pool[-1].get("task","")
    got=rb.sample_smart(q, n=4, category=cat)
    print(cat, "| query len:", len(q), "| returned:", len(got))
