"""
link.py
Блок 11 — Класс Link (синапс Romul). Контейнер core.

Связь между блоками: усиливается при использовании,
ослабевает при забвении. Аналог синапса в мозге.
"""

import math
from datetime import datetime


class Link:
    """Синапс Romul — связь между блоками."""

    def __init__(self, source, target, weight=0.5,
                 link_type="excitatory", last_used=None, used_count=0):
        self.source = source
        self.target = target
        self.weight = float(weight)
        self.type = link_type
        self.last_used = last_used or datetime.now().isoformat()
        self.used_count = used_count

    # =========================================================
    # Обучение (пластичность)
    # =========================================================

    def strengthen(self, alpha=0.01):
        """Hebbian learning: связь усиливается при использовании."""
        self.weight = min(1.0, self.weight + alpha)
        self.last_used = datetime.now().isoformat()
        self.used_count += 1
        return self.weight

    def decay(self, factor=0.99):
        """Затухание: связь слабеет, если не используется."""
        self.weight = max(0.0, self.weight * factor)
        return self.weight

    def is_weak(self, threshold=0.1):
        """Слабая связь — кандидат на удаление."""
        return self.weight < threshold

    # =========================================================
    # Возраст
    # =========================================================

    def age_days(self):
        """Сколько дней прошло с последнего использования."""
        last = datetime.fromisoformat(self.last_used)
        delta = datetime.now() - last
        return delta.total_seconds() / 86400

    def age_seconds(self):
        """То же в секундах."""
        last = datetime.fromisoformat(self.last_used)
        return (datetime.now() - last).total_seconds()

    # =========================================================
    # Сериализация
    # =========================================================

    def to_dict(self):
        return {
            "source": self.source,
            "target": self.target,
            "weight": round(self.weight, 4),
            "type": self.type,
            "last_used": self.last_used,
            "used_count": self.used_count,
        }

    @classmethod
    def from_dict(cls, d):
        return cls(
            source=d["source"],
            target=d["target"],
            weight=d.get("weight", 0.5),
            link_type=d.get("type", "excitatory"),
            last_used=d.get("last_used"),
            used_count=d.get("used_count", 0),
        )

    def key(self):
        return f"{self.source} -> {self.target}"

    def __repr__(self):
        return (f"Link({self.source} -> {self.target}, "
                f"w={self.weight:.3f}, used={self.used_count}, "
                f"age={self.age_days():.1f}d)")


# ============================================================
# Тестирование при прямом запуске
# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print("Тест класса Link")
    print("=" * 60)
    print()

    link = Link("block_lm_v1", "block_tokenizer_v1", weight=0.5)
    print(f"Создана связь: {link}")
    print()

    # Усиление
    print("--- Усиление (5 раз по 0.01) ---")
    for i in range(5):
        w = link.strengthen()
        print(f"  Шаг {i+1}: weight = {w:.4f}")
    print()

    # Затухание
    print("--- Затухание (5 раз по 0.99) ---")
    for i in range(5):
        w = link.decay()
        print(f"  Шаг {i+1}: weight = {w:.4f}")
    print()

    # Проверка слабости
    print(f"Слабая? (threshold=0.1): {link.is_weak()}")
    print()

    # Возраст
    print(f"Возраст: {link.age_days():.6f} дней ({link.age_seconds():.2f} сек)")
    print()

    # Сериализация
    print("--- to_dict / from_dict ---")
    d = link.to_dict()
    print(d)
    link2 = Link.from_dict(d)
    print(f"Восстановлено: {link2}")
    print(f"Совпадает: {link.to_dict() == link2.to_dict()}")
    print()

    print("=" * 60)
    print("Link работает.")
    print("=" * 60)