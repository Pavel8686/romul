"""
auto_tune.py
Блок 14 — Auto-Tuning. Контейнер meta. Версия Romul v1.0.

Простой grid search для подбора гиперпараметров.
Демонстрация на синтетической задаче.
"""

import itertools
import json
from pathlib import Path
from datetime import datetime


class AutoTuner:
    """Простой grid search."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)

    def grid_search(self, param_grid, objective_fn):
        """
        Перебирает все комбинации параметров и возвращает лучшие.

        param_grid: dict {param_name: [values]}
        objective_fn: callable(**params) -> float (чем больше, тем лучше)
        """
        keys = list(param_grid.keys())
        values = list(param_grid.values())
        combos = list(itertools.product(*values))

        results = []
        for combo in combos:
            params = dict(zip(keys, combo))
            score = objective_fn(**params)
            results.append({"params": params, "score": round(score, 4)})

        results.sort(key=lambda x: -x["score"])
        return results

    def save_report(self, results, name="autotune"):
        """Сохраняет отчёт в meta/reports."""
        reports_dir = self.root / "containers" / "meta" / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)
        fname = f"{name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(reports_dir / fname, "w", encoding="utf-8") as f:
            json.dump({
                "timestamp": datetime.now().isoformat(),
                "results": results,
                "best": results[0] if results else None,
            }, f, ensure_ascii=False, indent=2)
        return reports_dir / fname


if __name__ == "__main__":
    print("=" * 60)
    print("Auto-Tuning Romul — демонстрация")
    print("=" * 60)
    print()

    def fake_objective(lr, hidden, dropout):
        """
        Имитация "точности модели" по гиперпараметрам.
        Оптимум: lr=0.001, hidden=128, dropout=0.2
        """
        score = 1.0
        score -= abs(lr - 0.001) * 100
        score -= abs(hidden - 128) / 500
        score -= abs(dropout - 0.2) * 0.5
        return max(0.0, score)

    grid = {
        "lr":      [0.1, 0.01, 0.001, 0.0001],
        "hidden":  [32, 64, 128, 256],
        "dropout": [0.0, 0.1, 0.2, 0.3],
    }

    tuner = AutoTuner()
    print(f"Перебираем {len(grid['lr']) * len(grid['hidden']) * len(grid['dropout'])} комбинаций...")
    print()

    results = tuner.grid_search(grid, fake_objective)

    print("Топ-5:")
    for r in results[:5]:
        print(f"  score={r['score']:.4f} | {r['params']}")
    print()

    path = tuner.save_report(results, "demo")
    print(f"Отчёт: {path}")
    print()
    print("=" * 60)
    print("AutoTuner работает.")
    print("=" * 60)