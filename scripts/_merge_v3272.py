# _merge_v3272.py — V3.27.2: Temporal Knowledge 2.0
import ast
from pathlib import Path

TK = Path("scripts/temporal_knowledge.py")
CHAT = Path("scripts/chat.py")

# ===== 1. temporal_knowledge.py: 4 метода после timeline =====
tk_src = TK.read_text(encoding="utf-8")
tk_lines = tk_src.splitlines()
print(f"temporal_knowledge.py lines: {len(tk_lines)}")

# Guards
assert 'def timeline' in tk_src, "no timeline"
assert 'def stats' in tk_src, "no stats"

# Найти конец timeline (перед def stats)
tl_start = None
for i, l in enumerate(tk_lines):
    if l.startswith("    def timeline(self, topic"):
        tl_start = i
        break
assert tl_start is not None, "timeline start not found"
stats_start = None
for i in range(tl_start + 1, len(tk_lines)):
    if tk_lines[i].startswith("    def stats(self):"):
        stats_start = i
        break
assert stats_start is not None, "stats start not found"
print(f"timeline: {tl_start+1}..{stats_start}, stats: {stats_start+1}")

# 4 новых метода (вставить перед stats)
new_methods = '''    # =========================================================
    # V3.27.2: Temporal Knowledge 2.0
    # =========================================================

    def events_timeline(self, date_from=None, date_to=None):
        """V3.27.2: timeline событий из EventsDB."""
        from events_db import EventsDB
        events = EventsDB(self.root)
        return events.get_events(date_from=date_from, date_to=date_to, limit=200)

    def temporal_graph(self):
        """V3.27.2: граф событий (NetworkX DiGraph)."""
        import networkx as nx
        from events_db import EventsDB
        g = nx.DiGraph()
        events = EventsDB(self.root).get_events(limit=500)
        for e in events:
            eid = "event_" + str(e.get("id", "?"))
            g.add_node(eid, type="event", date=e.get("date"),
                       event_type=e.get("event_type"),
                       description=e.get("description", ""),
                       impact=e.get("impact", 0))
        try:
            from knowledge_graph import KnowledgeGraph
            kg = KnowledgeGraph(self.root)
            kg_nodes = set(kg.graph.nodes())
            for e in events:
                desc = (e.get("description", "") or "").lower()
                eid = "event_" + str(e.get("id", "?"))
                for node in kg_nodes:
                    if node.lower() in desc:
                        g.add_edge(eid, node, relation="mentions")
        except Exception:
            pass
        return g

    def causal_timeline(self, topic):
        """V3.27.2: causal timeline — creative гипотезы + события."""
        from scientific_discovery import ScientificDiscovery
        sd = ScientificDiscovery(self.root)
        creative = sd.generate_creative_hypotheses(topic, n=5)
        events = self.events_timeline()
        related = [e for e in events
                   if topic.lower() in ((e.get("description", "") or "") + (e.get("event_type", "") or "")).lower()]
        return {
            "topic": topic,
            "creative_hypotheses": creative,
            "related_events": related,
        }

    def impact_chain(self, event_id, depth=2):
        """V3.27.2: цепочка влияний события (BFS)."""
        g = self.temporal_graph()
        eid = "event_" + str(event_id)
        if eid not in g:
            return []
        result = [(eid, 0)]
        visited = {eid}
        frontier = [eid]
        for d in range(1, depth + 1):
            next_frontier = []
            for node in frontier:
                for _, target in g.out_edges(node):
                    if target not in visited:
                        visited.add(target)
                        result.append((target, d))
                        next_frontier.append(target)
            frontier = next_frontier
        return result

'''

new_tk = tk_lines[:stats_start] + new_methods.split("\n") + tk_lines[stats_start:]
print(f"new temporal_knowledge.py lines: {len(new_tk)}")
assert 300 <= len(new_tk) <= 350, f"unexpected tk length: {len(new_tk)}"

# Backup
TK.with_suffix(".py.bak_before_v3272").write_text(tk_src, encoding="utf-8")

# Write
new_tk_src = "\n".join(new_tk) + "\n"
TK.write_text(new_tk_src, encoding="utf-8")
ast.parse(new_tk_src)
print("temporal_knowledge.py SYNTAX OK")

# ===== 2. chat.py: /temporal events|causal|graph =====
chat_src = CHAT.read_text(encoding="utf-8")
chat_lines = chat_src.splitlines()
print(f"chat.py lines: {len(chat_lines)}")

# Guards
assert chat_lines[459] == '        elif cmd == "/temporal":', f"460: {chat_lines[459]!r}"
assert "# === V3.21: хронология событий ===" in chat_lines[478], f"479: {chat_lines[478]!r}"

# Вставить 3 подкоманды после 478 (0-based 477)
temporal_extra = '''            elif sub == "events" and len(args) >= 3:
                start, end = args[1], args[2]
                events = self.temporal.events_timeline(start, end)
                print(f"  События с {start} по {end}: {len(events)}")
                for e in events:
                    print(f"    {e['date']} [{e.get('event_type')}] {e.get('description', '')[:60]} (impact={e.get('impact', 0)})")
            elif sub == "causal" and len(args) >= 2:
                topic = " ".join(args[1:])
                r = self.temporal.causal_timeline(topic)
                print(f"  Causal timeline '{r['topic']}':")
                print(f"  Creative гипотез: {len(r['creative_hypotheses'])}")
                for h in r["creative_hypotheses"]:
                    print(f"    - {h.get('pattern', h.get('text', ''))} (conf={h.get('confidence', 0.5)})")
                print(f"  Связанных событий: {len(r['related_events'])}")
                for e in r["related_events"]:
                    print(f"    {e['date']} [{e.get('event_type')}] {e.get('description', '')[:60]}")
            elif sub == "graph":
                g = self.temporal.temporal_graph()
                print(f"  Граф событий: {g.number_of_nodes()} узлов, {g.number_of_edges()} рёбер")
'''

new_chat = chat_lines[:478] + temporal_extra.split("\n") + chat_lines[478:]
print(f"new chat.py lines: {len(new_chat)}")
assert 980 <= len(new_chat) <= 1000, f"unexpected chat length: {len(new_chat)}"

# Backup
CHAT.with_suffix(".py.bak_before_v3272").write_text(chat_src, encoding="utf-8")

# Write
new_chat_src = "\n".join(new_chat) + "\n"
CHAT.write_text(new_chat_src, encoding="utf-8")
ast.parse(new_chat_src)
print("chat.py SYNTAX OK")
