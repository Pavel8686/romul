# _merge_v3272b.py — V3.27.2b: /temporal events|causal|graph (перед else:)
import ast
from pathlib import Path

CHAT = Path("scripts/chat.py")
src = CHAT.read_text(encoding="utf-8")
lines = src.splitlines()
print(f"chat.py lines: {len(lines)}")

# Guards
assert 970 <= len(lines) <= 985, f"unexpected length: {len(lines)}"
assert lines[459] == '        elif cmd == "/temporal":', f"460: {lines[459]!r}"
assert 'else:' in lines[476], f"477: {lines[476]!r}"  # else: на 477
assert "Статистика: {self.temporal.stats()}" in lines[477], f"478: {lines[477]!r}"

# Вставить temporal_extra ПЕРЕД else: (477 = 0-based 476)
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

new = lines[:476] + temporal_extra.split("\n") + lines[476:]
print(f"new lines: {len(new)}")
assert 985 <= len(new) <= 1005, f"unexpected new length: {len(new)}"

# Backup
CHAT.with_suffix(".py.bak_before_v3272b").write_text(src, encoding="utf-8")

# Write
new_src = "\n".join(new) + "\n"
CHAT.write_text(new_src, encoding="utf-8")
print("written")

# Verify
ast.parse(new_src)
print("SYNTAX OK")
