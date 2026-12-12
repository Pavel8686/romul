# _merge_v3271.py — V3.27.1: Creative Discovery
import ast
from pathlib import Path

SD = Path("scripts/scientific_discovery.py")
src = SD.read_text(encoding="utf-8")
lines = src.splitlines()
print(f"lines: {len(lines)}")

# Guards
assert 280 <= len(lines) <= 340, f"unexpected length: {len(lines)}"

# Найти generate_hypotheses конец (следующий def после 126)
gh_start = None
for i, l in enumerate(lines):
    if l.startswith("    def generate_hypotheses(self, topic"):
        gh_start = i
        break
assert gh_start is not None, "generate_hypotheses not found"
gh_end = None
for j in range(gh_start + 1, len(lines)):
    if lines[j].startswith("    def ") and j > gh_start + 1:
        gh_end = j
        break
assert gh_end is not None, "generate_hypotheses end not found"
print(f"generate_hypotheses: {gh_start+1}..{gh_end}")

# Найти discover: строка "hypotheses = self.generate_hypotheses"
disc_hyp = None
for i, l in enumerate(lines):
    if "hypotheses = self.generate_hypotheses(topic, collection)" in l:
        disc_hyp = i
        break
assert disc_hyp is not None, "discover hypotheses line not found"
print(f"discover hypotheses at line {disc_hyp+1}")

# Найти _print_result: блок hypotheses (257-261)
pr_hyp = None
for i, l in enumerate(lines):
    if 'if result["hypotheses"]:' in l:
        pr_hyp = i
        break
assert pr_hyp is not None, "_print_result hypotheses not found"
# Конец блока — до print('=' * 60) или следующей def
pr_hyp_end = None
for j in range(pr_hyp + 1, len(lines)):
    if lines[j].startswith("    def ") or lines[j].strip() == 'print(f"\\n{\'=\'*60}")':
        pr_hyp_end = j
        break
print(f"_print_result hypotheses: {pr_hyp+1}..{pr_hyp_end}")

# Найти stats: return { ... }
stats_start = None
for i, l in enumerate(lines):
    if l.startswith("    def stats(self):"):
        stats_start = i
        break
assert stats_start is not None, "stats not found"
stats_ret = None
for i in range(stats_start, len(lines)):
    if "return {" in lines[i]:
        stats_ret = i
        break
assert stats_ret is not None, "stats return not found"
# Конец return — до "}"
stats_ret_end = None
for j in range(stats_ret + 1, len(lines)):
    if lines[j].strip() == "}":
        stats_ret_end = j
        break
print(f"stats return: {stats_ret+1}..{stats_ret_end+1}")

# ===== 1. Новый метод generate_creative_hypotheses (после gh_end) =====
new_creative = '''    def generate_creative_hypotheses(self, topic, n=5):
        """V3.27.1: каузальные гипотезы (если A -> то B)."""
        hypotheses = []
        topic_lower = topic.lower()

        # 1. Из графа знаний
        try:
            from knowledge_graph import KnowledgeGraph
            kg = KnowledgeGraph(self.root)
            node = None
            for n_ in kg.graph.nodes():
                if topic_lower in n_.lower():
                    node = n_
                    break
            if node:
                for _, target, data in kg.graph.out_edges(node, data=True):
                    rel = data.get("relation", "related_to")
                    if rel in ("influences", "causes", "sets", "depends_on"):
                        hypotheses.append({
                            "type": "creative",
                            "pattern": "если " + node + " " + rel + " -> " + target,
                            "source": node,
                            "target": target,
                            "relation": rel,
                            "confidence": 0.5,
                        })
        except Exception as e:
            print("  Creative: KG ошибка: " + str(e))

        # 2. Финансовые шаблоны (каузальные)
        FINANCIAL_PATTERNS = [
            ("Ключевая ставка", "растёт", "Рубль", "укрепляется", 0.7),
            ("Ключевая ставка", "растёт", "Акции", "падают", 0.65),
            ("Ключевая ставка", "падает", "Рубль", "слабеет", 0.7),
            ("Инфляция", "растёт", "Ключевая ставка", "растёт", 0.8),
            ("Нефть", "растёт", "Рубль", "укрепляется", 0.75),
            ("Нефть", "падает", "Рубль", "слабеет", 0.75),
            ("Инфляция", "растёт", "Акции", "падают", 0.6),
            ("ВВП", "растёт", "Акции", "растут", 0.6),
        ]
        for src_, src_action, tgt, tgt_action, conf in FINANCIAL_PATTERNS:
            if topic_lower in src_.lower() or topic_lower in tgt.lower():
                hypotheses.append({
                    "type": "creative",
                    "pattern": "если " + src_ + " " + src_action + " -> " + tgt + " " + tgt_action,
                    "source": src_,
                    "target": tgt,
                    "relation": "causes",
                    "confidence": conf,
                })

        # 3. Дедупликация
        seen = set()
        unique = []
        for h in hypotheses:
            key = h["pattern"]
            if key not in seen:
                seen.add(key)
                unique.append(h)

        return unique[:n]

'''

# ===== 2. Правка discover (после disc_hyp) =====
disc_insert = [
    "        # V3.27.1: creative discovery",
    "        creative = self.generate_creative_hypotheses(topic)",
    '        print(f"  Creative: {len(creative)}")',
    "        hypotheses.extend(creative)",
]

# ===== 3. Правка _print_result (замена pr_hyp..pr_hyp_end) =====
new_print = '''        if result["hypotheses"]:
            regular = [h for h in result["hypotheses"] if h.get("type") == "hypothesis"]
            creative = [h for h in result["hypotheses"] if h.get("type") == "creative"]
            if regular:
                print(f"\\n💡 Гипотезы ({len(regular)}):")
                for h in regular:
                    print(f"  - {h['text']}")
                    print(f"    (conf={h['confidence']}, basis={h['basis']})")
            if creative:
                print(f"\\n🎨 Creative гипотезы ({len(creative)}):")
                for h in creative:
                    print(f"  - {h['pattern']} (conf={h.get('confidence', 0.5)})")
'''.split("\n")

# ===== 4. Правка stats (замена stats_ret..stats_ret_end) =====
new_stats = '''        total_creative = sum(1 for d in discoveries for h in d.get("hypotheses", []) if h.get("type") == "creative")
        return {
            "total_discoveries": len(discoveries),
            "total_contradictions": total_contradictions,
            "total_gaps": total_gaps,
            "total_hypotheses": total_hypotheses,
            "total_creative": total_creative,
            "topics": list({d["topic"] for d in discoveries}),
        }'''.split("\n")

# Собрать: пройти по строкам, вставить/заменить в нужных местах
new = []
i = 0
while i < len(lines):
    # 1. После gh_end — вставить new_creative
    if i == gh_end:
        new.extend(new_creative.split("\n"))
        new.append(lines[i])
        i += 1
        continue
    # 2. После disc_hyp — вставить disc_insert
    if i == disc_hyp:
        new.append(lines[i])
        new.extend(disc_insert)
        i += 1
        continue
    # 3. Заменить pr_hyp..pr_hyp_end
    if i == pr_hyp:
        new.extend(new_print)
        i = pr_hyp_end
        continue
    # 4. Заменить stats_ret..stats_ret_end
    if i == stats_ret:
        new.extend(new_stats)
        i = stats_ret_end + 1
        continue
    new.append(lines[i])
    i += 1

print(f"new lines: {len(new)}")
assert 330 <= len(new) <= 400, f"unexpected new length: {len(new)}"

# Backup
bak = SD.with_suffix(".py.bak_before_v3271")
bak.write_text(src, encoding="utf-8")
print(f"backup: {bak}")

# Write
new_src = "\n".join(new) + "\n"
SD.write_text(new_src, encoding="utf-8")
print("written")

# Verify
ast.parse(new_src)
print("SYNTAX OK")
