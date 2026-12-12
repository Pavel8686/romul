# G:\Romul\scripts\_write_meta_critic_test.py
from pathlib import Path

CONTENT = r'''# G:\Romul\scripts\_test_meta_critic_e5.py
"""Замер MetaCritic.assess на e5-base — для калибровки порогов explore/reject."""
import os, sys
_ROOT = r"G:\Romul"
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from scripts.meta_critic import MetaCritic

def main():
    mc = MetaCritic()
    # Пары: (a, b, метка, ожидание)
    pairs = [
        # родственные (должно быть explore)
        ("сложение двух чисел", "функция add(a, b)", "родственные", "explore"),
        ("чтение CSV", "парсинг файлов", "родственные", "explore"),
        ("сортировка слиянием", "алгоритм merge sort", "идентичные", "reject"),
        ("Если ставка растёт", "Если инфляция замедляется", "finance-родственные", "explore"),
        ("риск портфеля", "диверсификация активов", "finance-родственные", "explore"),
        # далёкие (должно быть reject)
        ("сложение двух чисел", "варка кофе на Марсе", "далёкие", "reject"),
        ("сложение двух чисел", "квантовая телепортация", "далёкие", "reject"),
        ("управление дроном", "проверка чётности", "далёкие", "reject"),
        ("Если ставка растёт", "Если курс рубля к Марсу падает", "finance-абсурд", "reject"),
        ("риск портфеля", "квантовая телепортация денег", "finance-абсурд", "reject"),
    ]
    print(f"{'pair':35} {'score':>6} {'action':>10} {'expect':>10} {'ok?':>4}")
    print("-" * 70)
    results = []
    for a, b, label, expect in pairs:
        try:
            r = mc.assess(a, b)
            score = float(r.get("score", 0))
            action = r.get("action", "?")
        except Exception as e:
            print(f"{label:35} ERROR: {e}")
            continue
        ok = (action == expect)
        results.append((label, score, action, expect, ok))
        print(f"{label:35} {score:6.3f} {action:>10} {expect:>10} {'✓' if ok else '✗':>4}")

    # Статистика
    if results:
        scores = [s for _, s, _, _, _ in results]
        explore_scores = [s for _, s, a, _, _ in results if a == "explore"]
        reject_scores = [s for _, s, a, _, _ in results if a == "reject"]
        print("\n=== Статистика ===")
        print(f"  всего пар: {len(results)}")
        print(f"  score диапазон: {min(scores):.3f} .. {max(scores):.3f}")
        print(f"  explore: {len(explore_scores)} шт" +
              (f", score {min(explore_scores):.3f}..{max(explore_scores):.3f}" if explore_scores else ""))
        print(f"  reject:  {len(reject_scores)} шт" +
              (f", score {min(reject_scores):.3f}..{max(reject_scores):.3f}" if reject_scores else ""))
        correct = sum(1 for *_, ok in results if ok)
        print(f"  верно: {correct}/{len(results)}")

if __name__ == "__main__":
    main()
'''

out = Path(r"G:\Romul\scripts\_test_meta_critic_e5.py")
out.write_text(CONTENT, encoding="utf-8")
print(f"written: {out} ({out.stat().st_size} bytes)")