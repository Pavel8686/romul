# G:\Romul\scripts\_write_meta_critic_e5.py
"""Перезапись meta_critic.py на e5-base (768 dim, scripts.embedder)."""
import os, sys
from pathlib import Path
_ROOT = r"G:\Romul"

current = Path(_ROOT) / "scripts" / "meta_critic.py"
if current.exists():
    bak = current.with_suffix(".py.bak.v4211")
    if not bak.exists():
        bak.write_bytes(current.read_bytes())
        print(f"backup: {bak}")

CONTENT = r'''# G:\Romul\scripts\meta_critic.py
"""Meta-Critic — оценка перспективности комбинации знаний (e5-base, 768 dim).

V4.21.1: переход с MiniLM (384 dim) на e5-base (768 dim) — унификация с VectorStore.
Сходство 0.05-0.50 = «связаны, но разные» → перспективно (explore).
Сходство < 0.05 = «про разное» → бессмысленно (reject).
Сходство > 0.50 = «одно и то же» → тривиально (reject).

Пороги будут откалиброваны по замеру _test_meta_critic_e5.py.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np


class MetaCritic:
    def __init__(self):
        from scripts.embedder import Embedder
        self.embedder = Embedder()  # e5-base, 768 dim

    def similarity(self, a, b):
        # e5: passage: для обоих (это фрагменты, не запрос)
        vecs = self.embedder.embed_batch([a, b])
        ea, eb = vecs[0], vecs[1]
        na = float(np.linalg.norm(ea))
        nb = float(np.linalg.norm(eb))
        if na == 0 or nb == 0:
            return 0.0
        return float(np.dot(ea, eb) / (na * nb))

    def assess(self, chunk_a, chunk_b):
        sim = self.similarity(chunk_a, chunk_b)
        # V4.21.1: временные пороги (0.05 / 0.50), калибровка по замеру
        if sim < 0.05:
            return {"score": sim, "action": "reject",
                    "reason": "фрагменты про разное"}
        if sim > 0.50:
            return {"score": sim, "action": "reject",
                    "reason": "фрагменты тривиально похожи"}
        return {"score": sim, "action": "explore",
                "reason": "связаны, но разные — перспективно"}


if __name__ == "__main__":
    mc = MetaCritic()
    a = "Бинарный поиск делит массив пополам"
    b = "Сортировка слиянием рекурсивно делит массив"
    c = "Рецепт борща: свекла, капуста, мясо"
    print("a-b:", mc.assess(a, b))
    print("a-c:", mc.assess(a, c))
'''

out = Path(_ROOT) / "scripts" / "meta_critic.py"
out.write_text(CONTENT, encoding="utf-8")
print(f"written: {out} ({out.stat().st_size} bytes)")