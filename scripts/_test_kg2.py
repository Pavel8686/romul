import sys
sys.path.insert(0, '.')
from scripts.knowledge_graph import KnowledgeGraph
kg = KnowledgeGraph()
print("before:", kg.stats())
print()
result = kg.add_from_corpus("knowledge_finance", limit=500, batch_size=50)
print()
print("result:", result)
print("after:", kg.stats())
