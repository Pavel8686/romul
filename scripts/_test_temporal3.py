import sys
from pathlib import Path
sys.path.insert(0, str(Path("scripts").resolve()))
from temporal_knowledge import TemporalKnowledge
from chat import RomulChat

tk = TemporalKnowledge()
print("=== events_timeline ===")
for e in tk.events_timeline("2026-01-01", "2026-12-31")[:5]:
    print(f"  {e['date']} [{e.get('event_type')}] {e.get('description', '')[:60]}")
print("\n=== temporal_graph ===")
g = tk.temporal_graph()
print(f"  {g.number_of_nodes()} узлов, {g.number_of_edges()} рёбер")
print("\n=== causal_timeline ===")
r = tk.causal_timeline("ставка")
print(f"  Creative: {len(r['creative_hypotheses'])}, events: {len(r['related_events'])}")
print("\n=== impact_chain ===")
print(f"  {tk.impact_chain(1, depth=2)}")

print("\n=== /temporal events ===")
c = RomulChat()
c.handle_command("/temporal events 2026-01-01 2026-12-31")
print("\n=== /temporal graph ===")
c.handle_command("/temporal graph")
