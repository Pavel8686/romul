import json
from pathlib import Path
from collections import Counter

ROOT = Path(r"G:\Romul")
inbox = ROOT / "data" / "inbox"
state_file = inbox / "watcher_state.json"

state = json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {}
processed_names = set(state.get("processed", []))
processed_hashes = set(state.get("processed_hashes", []))
processed_titles = set(state.get("processed_titles", []))

print("STATE: names=%d hashes=%d titles=%d" % (len(processed_names), len(processed_hashes), len(processed_titles)))
print("=" * 60)

ext_counter = Counter()
new_files = []
for p in sorted(inbox.rglob("*")):
    if not p.is_file():
        continue
    rel = p.relative_to(inbox)
    top = rel.parts[0] if rel.parts else "?"
    # skip the watcher's own output dirs
    if top in ("processed", "read_books", "scans", "crash", "djvu"):
        continue
    ext_counter[(top, p.suffix.lower())] += 1
    already = p.name in processed_names
    if not already:
        new_files.append((top, str(rel), p.stat().st_size))

print("PENDING (not yet processed):")
print("  by folder/ext:", dict(ext_counter))
print("  total new:", len(new_files))
for top, rel, sz in new_files[:40]:
    print("    [%s] %s  (%.1f MB)" % (top, rel, sz/1e6))
