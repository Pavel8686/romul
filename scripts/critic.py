"""Critic — оценка уверенности и новизны.

Новизна = комбинация минимальной дистанции и среднего по топ-3.
Если все топ-3 далеко — задача новая, даже если «есть похожие слова».
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.vector_store import VectorStore


class Critic:
    def __init__(self, vs=None):
        self.vs = vs or VectorStore()

    def novelty(self, question, category="general"):
        """0 = знакомо, 1 = совершенно ново."""
        try:
            results = self.vs.search(
                question, n_results=3,
                collection=f"knowledge_{category}",
            ) or []
            if not results:
                return 1.0
            distances = []
            for r in results:
                if isinstance(r, dict):
                    d = r.get("distance")
                    if d is None:
                        meta = r.get("metadata") or {}
                        d = meta.get("distance", 1.0) if isinstance(meta, dict) else 1.0
                    distances.append(float(d))
            if not distances:
                return 1.0
            # Комбинация: min + среднее (среднее важно, если все топ-3 далеко)
            min_d = min(distances)
            avg_d = sum(distances) / len(distances)
            # novelty = взвешенная сумма
            return min(1.0, max(0.0, 0.6 * min_d + 0.4 * avg_d))
        except Exception:
            return 0.5

    def judge(self, question, category="general"):

        if category == "coding":

            return {"novelty": 0.0, "action": "answer",

                    "reason": "coding — pytest проверит"}

        nov = self.novelty(question, category)

        if nov > 0.13:

            return {"novelty": nov, "action": "learn",

                    "reason": f"novelty={nov:.3f} > 0.13"}

        if nov > 0.10:

            return {"novelty": nov, "action": "answer_cautious",

                    "reason": f"novelty={nov:.3f} > 0.10"}

        return {"novelty": nov, "action": "answer",

                "reason": f"novelty={nov:.3f} <= 0.10"}
