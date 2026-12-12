import sys
from pathlib import Path
sys.path.insert(0, str(Path("scripts").resolve()))
from health import HealthMonitor

hm = HealthMonitor()
print("=== check_rag_speed ===")
print(hm.check_rag_speed())
print("\n=== check_cache_hit_rate ===")
print(hm.check_cache_hit_rate())
print("\n=== check_vstore_size ===")
print(hm.check_vstore_size())
print("\n=== check_all ===")
r = hm.check_all()
print(f"  base: health_score={r['base'].get('health_score', '?')}")
print(f"  rag: cosine={r['rag_speed']['cosine_sec']}s, hybrid_first={r['rag_speed']['hybrid_first_sec']}s, cached={r['rag_speed']['hybrid_cached_sec']}s")
print(f"  cache: {r['cache']['bm25_cache_size']} коллекций")
print(f"  vstore: {r['vstore']['total_chunks']} чанков в {r['vstore']['collection_count']} коллекциях")
