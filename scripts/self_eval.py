"""
self_eval.py
Блок 14 — Self-Evaluation. Контейнер meta. Версия Romul v1.0.

Romul оценивает свои ответы:
- confidence,
- consistency (не противоречит ли себе),
- length sanity.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from memory import Memory


class SelfEvaluator:
    """Самооценка Romul."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.memory = Memory(self.root)

    def evaluate_text(self, text):
        """Оценивает качество сгенерированного текста."""
        metrics = {}

        # 1. Длина
        metrics["length"] = len(text)
        metrics["length_score"] = (
            1.0 if 20 <= len(text) <= 200
            else 0.5 if len(text) < 20
            else 0.3
        )

        # 2. Доля пробелов / букв (эвристика связности)
        chars = [c for c in text if c not in ("\n",)]
        if chars:
            space_ratio = chars.count(" ") / len(chars)
            metrics["space_ratio"] = round(space_ratio, 3)
            metrics["space_score"] = 1.0 if 0.05 <= space_ratio <= 0.2 else 0.5
        else:
            metrics["space_ratio"] = 0.0
            metrics["space_score"] = 0.0

        # 3. Разнообразие символов
        unique = len(set(text))
        metrics["unique_chars"] = unique
        metrics["diversity_score"] = min(1.0, unique / 15)

        # 4. Confidence (композит)
        metrics["quality_score"] = round(
            0.3 * metrics["length_score"] +
            0.3 * metrics["space_score"] +
            0.4 * metrics["diversity_score"],
            3
        )

        return metrics

    def evaluate_self_consistency(self):
        """Проверяет, не противоречит ли Romul сам себе в semantic memory."""
        semantic = self.memory.list_all("semantic")
        conflicts = 0
        for i, s1 in enumerate(semantic):
            for s2 in semantic[i+1:]:
                if self._contradict(s1["content"], s2["content"]):
                    conflicts += 1
        return {
            "semantic_count": len(semantic),
            "conflicts": conflicts,
            "consistency_score": round(1.0 - conflicts / max(1, len(semantic)), 3),
        }

    def _contradict(self, t1, t2):
        t1 = t1.lower().strip()
        t2 = t2.lower().strip()
        return t1 == "не " + t2 or t2 == "не " + t1


if __name__ == "__main__":
    print("=" * 60)
    print("Self-Evaluation Romul")
    print("=" * 60)
    print()

    se = SelfEvaluator()

    # Тест на текстах разного качества
    texts = [
        "привет мир как дела",
        "нейросеть учится понимать контекст и предсказывать следующий символ",
        "аааааа",
        "",
    ]

    for t in texts:
        print(f"Текст: {t!r}")
        m = se.evaluate_text(t)
        print(f"  length={m['length']}, unique={m['unique_chars']}, "
              f"space_ratio={m['space_ratio']}")
        print(f"  quality_score = {m['quality_score']}")
        print()

    print("--- Self-consistency ---")
    c = se.evaluate_self_consistency()
    print(f"  Semantic записей: {c['semantic_count']}")
    print(f"  Конфликтов:       {c['conflicts']}")
    print(f"  Consistency:      {c['consistency_score']}")
    print()

    print("=" * 60)
    print("Self-Evaluation работает.")
    print("=" * 60)