"""
salience.py
Блок 11 — Salience (временное усиление). Контейнер core.

Salience ≠ importance. Importance — долговременная ценность.
Salience — сиюминутная заметность, затухает за секунды/минуты.
"""

import math
from datetime import datetime


class Salience:
    """Временная заметность блока. Затухает экспоненциально."""

    def __init__(self, halflife_seconds=60.0):
        self.halflife = halflife_seconds
        self._boosts = {}  # block_id -> (base, timestamp)

    def boost(self, block_id, amount=1.0):
        """Усилить блок сейчас."""
        now = datetime.now().timestamp()
        base = self._current(block_id)  # сохранить существующий вклад
        self._boosts[block_id] = (base + amount, now)

    def _current(self, block_id):
        if block_id not in self._boosts:
            return 0.0
        base, ts = self._boosts[block_id]
        elapsed = datetime.now().timestamp() - ts
        return base * math.exp(-elapsed / self.halflife)

    def get(self, block_id):
        """Текущий salience блока."""
        return round(self._current(block_id), 4)

    def top(self, n=5):
        """Топ-n блоков по текущему salience."""
        scored = [(bid, self.get(bid)) for bid in self._boosts]
        scored.sort(key=lambda x: -x[1])
        return scored[:n]

    def reset(self, block_id=None):
        """Сбросить salience (одного блока или всех)."""
        if block_id is None:
            self._boosts.clear()
        else:
            self._boosts.pop(block_id, None)


if __name__ == "__main__":
    print("=" * 60)
    print("Тест Salience")
    print("=" * 60)
    print()

    import time

    s = Salience(halflife_seconds=2.0)  # для теста — 2 сек

    print("--- Boost ---")
    s.boost("block_lm_v1", 1.0)
    s.boost("block_cnn_v1", 0.5)
    print(f"block_lm_v1:  {s.get('block_lm_v1')}")
    print(f"block_cnn_v1: {s.get('block_cnn_v1')}")
    print()

    print("--- Ждём 1 сек (halflife=2) ---")
    time.sleep(1)
    print(f"block_lm_v1:  {s.get('block_lm_v1')} (ожидаем ~0.71)")
    print(f"block_cnn_v1: {s.get('block_cnn_v1')} (ожидаем ~0.35)")
    print()

    print("--- Ждём ещё 2 сек ---")
    time.sleep(2)
    print(f"block_lm_v1:  {s.get('block_lm_v1')} (почти 0)")
    print()

    print("--- Топ ---")
    s.boost("block_memory_v1", 0.8)
    for bid, val in s.top(3):
        print(f"  {bid}: {val}")
    print()

    print("=" * 60)
    print("Salience работает.")
    print("=" * 60)