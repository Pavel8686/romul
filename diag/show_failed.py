import _tee
import json
from pathlib import Path

tree = json.loads(Path(r"G:\Romul\data\knowledge_tree\coding.json").read_text(encoding="utf-8"))
failed_ids = tree.get("failed", [])
print(f"FAILED гипотез: {len(failed_ids)}")
for fid in failed_ids:
    node = tree["nodes"].get(fid, {})
    print(f"\n--- {fid} ---")
    print(f"text: {node.get('text', '')[:200]}")
    print(f"fitness: {node.get('fitness', 0)}")
    print(f"fossil_reason: {node.get('fossil_reason', '')[:200]}")
    print(f"lineage: {node.get('lineage', [])}")
