"""
health.py
Блок 14 — Health Monitor. Контейнер meta. Версия Romul v1.0.

Считает метрики здоровья Romul:
- средняя важность блоков,
- число слабых связей,
- число конфликтов,
- общий health score (0-100).
"""

import json
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from core import Core
from memory import Memory
from links_manager import LinksManager


class HealthMonitor:
    """Мониторинг здоровья Romul."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)

        self.core = Core(self.root)
        self.core.load()
        self.memory = Memory(self.root)
        self.links = LinksManager(self.root)
        self.links.load()

    def compute(self):
        """Возвращает метрики здоровья."""
        # 1. Средняя важность блоков
        block_importances = []
        for container in self.core.list_containers():
            for block_id in self.core.list_blocks(container):
                info = self.core.get_block(block_id)
                if info:
                    block_importances.append(info["meta"].get("importance", 0.5))
        avg_block_importance = (
            sum(block_importances) / len(block_importances)
            if block_importances else 0.0
        )

        # 2. Средняя важность памяти
        stats = self.memory.stats()
        memory_importances = []
        for t in ("working", "episodic", "semantic", "procedural"):
            memory_importances.append(stats.get(t, {}).get("avg_importance", 0.0))
        avg_memory_importance = sum(memory_importances) / 4

        # 3. Слабые связи
        weak_links = sum(1 for l in self.links.links if l.is_weak(threshold=0.3))

        # 4. Слабые связи в %
        total_links = len(self.links.links)
        weak_ratio = weak_links / total_links if total_links else 0.0

        # 5. Метрики core
        core_stats = self.core.stats()

        # 6. Health score (0-100)
        # Логика: чем выше важность блоков и памяти, тем лучше;
        # чем меньше слабых связей, тем лучше.
        health_score = (
            40 * avg_block_importance +
            30 * avg_memory_importance +
            30 * (1 - weak_ratio)
        )
        health_score = round(health_score, 1)

        return {
            "timestamp": datetime.now().isoformat(),
            "version": core_stats["version"],
            "containers": core_stats["containers"],
            "blocks": core_stats["blocks"],
            "links": total_links,
            "capabilities": core_stats["capabilities"],
            "avg_block_importance": round(avg_block_importance, 3),
            "avg_memory_importance": round(avg_memory_importance, 3),
            "weak_links": weak_links,
            "weak_ratio": round(weak_ratio, 3),
            "health_score": health_score,
        }

    def check_rag_speed(self):
        """V3.28.2: скорость RAG (cosine / hybrid first / hybrid cached)."""
        import time
        from rag import RAG
        rag = RAG(self.root)
        rag.use_hybrid = False
        t = time.time()
        rag.answer("Что такое RSI?", top_k=3)
        cosine_sec = round(time.time() - t, 2)
        rag.use_hybrid = True
        t = time.time()
        rag.answer("Что такое RSI?", top_k=3)
        hybrid_first_sec = round(time.time() - t, 2)
        t = time.time()
        rag.answer("Что такое RSI?", top_k=3)
        hybrid_cached_sec = round(time.time() - t, 2)
        return {
            "cosine_sec": cosine_sec,
            "hybrid_first_sec": hybrid_first_sec,
            "hybrid_cached_sec": hybrid_cached_sec,
            "bm25_cache_keys": list(rag._bm25_cache.keys()),
        }

    def check_cache_hit_rate(self):
        """V3.28.2: BM25-кэш (коллекции, use_hybrid, alpha)."""
        from rag import RAG
        rag = RAG(self.root)
        return {
            "bm25_cache_keys": list(rag._bm25_cache.keys()),
            "bm25_cache_size": len(rag._bm25_cache),
            "use_hybrid": rag.use_hybrid,
            "hybrid_alpha": rag.hybrid_alpha,
        }

    def check_vstore_size(self):
        """V3.28.2: размер коллекций VectorStore."""
        from vector_store import VectorStore
        vstore = VectorStore(self.root)
        collections = {}
        for name in vstore.list_collections():
            try:
                collections[name] = vstore.count(name)
            except Exception:
                collections[name] = 0
        return {
            "collections": collections,
            "total_chunks": sum(collections.values()),
            "collection_count": len(collections),
        }

    def check_all(self):
        """V3.28.2: полная проверка (core + rag + cache + vstore)."""
        return {
            "base": self.compute(),
            "rag_speed": self.check_rag_speed(),
            "cache": self.check_cache_hit_rate(),
            "vstore": self.check_vstore_size(),
        }


    def report(self, save=True):
        """Считает метрики и сохраняет отчёт."""
        m = self.compute()
        print("=" * 60)
        print("ЗДОРОВЬЕ ROMUL")
        print("=" * 60)
        print(f"  Версия:                v{m['version']}")
        print(f"  Контейнеров:           {m['containers']}")
        print(f"  Блоков:                {m['blocks']}")
        print(f"  Связей:                {m['links']}")
        print(f"  Capabilities:          {m['capabilities']}")
        print(f"  Средняя важность бл.:  {m['avg_block_importance']}")
        print(f"  Средняя важность пам.: {m['avg_memory_importance']}")
        print(f"  Слабых связей:         {m['weak_links']} ({m['weak_ratio']*100:.1f}%)")
        # V3.28.2: RAG / cache / vstore
        try:
            rs = self.check_rag_speed()
            print(f"  RAG (cosine):          {rs['cosine_sec']} сек")
            print(f"  RAG (hybrid first):    {rs['hybrid_first_sec']} сек")
            print(f"  RAG (hybrid cached):   {rs['hybrid_cached_sec']} сек")
            cs = self.check_cache_hit_rate()
            print(f"  BM25 cache:            {cs['bm25_cache_size']} коллекций {cs['bm25_cache_keys']}")
            vs = self.check_vstore_size()
            print(f"  VectorStore:           {vs['total_chunks']} чанков в {vs['collection_count']} коллекциях")
        except Exception as e:
            print(f"  V3.28.2 metrics: ошибка: {e}")

        print()
        print(f"  ❤  HEALTH SCORE: {m['health_score']} / 100")
        print("=" * 60)

        if save:
            reports_dir = self.root / "containers" / "meta" / "reports"
            reports_dir.mkdir(parents=True, exist_ok=True)
            name = f"health_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(reports_dir / name, "w", encoding="utf-8") as f:
                json.dump(m, f, ensure_ascii=False, indent=2)
            print(f"Отчёт: {reports_dir / name}")

        return m


if __name__ == "__main__":
    hm = HealthMonitor()
    hm.report()
