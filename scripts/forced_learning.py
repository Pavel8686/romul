"""
forced_learning.py
B3.5 — Forced Learning (ТЕСТОВЫЙ). Контейнер memory.

Romul сам генерирует гипотезы о смысле unknown-записей.
Включается через config.yaml → experimental.forced_learning = true.

По умолчанию ВЫКЛЮЧЕН. Включать только после проверки качества.
"""

import sys
import json
import yaml
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from unknown_memory import UnknownMemory


# Простые эвристики для генерации гипотез
PATTERNS = {
    "code_snippet": {
        "description": "Возможно, фрагмент кода",
        "check": lambda s: "(" in s or "=" in s or "def " in s or "print(" in s,
        "confidence": 0.75,
    },
    "path_or_file": {
        "description": "Возможно, путь к файлу или директории",
        "check": lambda s: "\\" in s or "/" in s or (s.count(".") >= 1 and " " not in s),
        "confidence": 0.7,
    },
    "command_typo": {
        "description": "Возможно, опечатка в команде",
        "check": lambda s: len(s) < 20 and s.isascii() and s.islower() and " " not in s,
        "confidence": 0.65,
    },
    "unknown_term": {
        "description": "Возможно, технический термин или понятие",
        "check": lambda s: (len(s) > 3 and " " in s and 
                            any(w.isascii() and w.islower() for w in s.split())),
        "confidence": 0.6,
    },
    "natural_phrase": {
        "description": "Возможно, естественная фраза на русском",
        "check": lambda s: any("а" <= c.lower() <= "я" for c in s) and " " in s,
        "confidence": 0.6,
    },
}


class ForcedLearning:
    """Принудительное обучение на unknown-записях (ТЕСТОВЫЙ)."""

    def __init__(self, root=None, force=False):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.unknown = UnknownMemory(self.root)
        self.enabled = force or self._check_config()

    def _check_config(self):
        """Читает флаг из config.yaml."""
        config_path = self.root / "config.yaml"
        if not config_path.exists():
            return False
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)
            return config.get("experimental", {}).get("forced_learning", False)
        except Exception:
            return False

    def generate_hypotheses(self, content):
        """Генерирует список гипотез для записи."""
        hypotheses = []
        for name, pattern in PATTERNS.items():
            if pattern["check"](content):
                hypotheses.append({
                    "type": name,
                    "description": pattern["description"],
                    "confidence": pattern["confidence"],
                })
        return hypotheses[:3]  # не больше 3

    def analyze_all(self, dry_run=True):
        """Анализирует все pending-записи."""
        if not self.enabled:
            print("Forced Learning ОТКЛЮЧЁН (config.yaml → experimental.forced_learning = false)")
            return {"enabled": False}

        pending = self.unknown.list_all(status="pending")
        print(f"Forced Learning: {len(pending)} записей в очереди")
        print()

        results = []
        for rec in pending:
            hyps = self.generate_hypotheses(rec["content"])
            if not hyps:
                print(f"  {rec['id']}: нет гипотез")
                continue

            # Берём лучшую гипотезу
            best = max(hyps, key=lambda h: h["confidence"])
            print(f"  {rec['id']}: '{rec['content'][:40]}'")
            print(f"    → {best['description']} (conf={best['confidence']})")

            if not dry_run:
                # Сохраняем гипотезы в запись
                rec["hypotheses"].extend(hyps)
                rec["force_attempts"] += 1

                # Если уверенность высокая — помечаем speculative
                if best["confidence"] >= 0.7:
                    rec["status"] = "speculative"
                    rec["notes"].append({
                        "timestamp": datetime.now().isoformat(),
                        "note": f"forced_learning: {best['description']}",
                    })
                self.unknown.update(rec)

            results.append({
                "id": rec["id"],
                "content": rec["content"],
                "best_hypothesis": best,
                "all_hypotheses": hyps,
            })

        print()
        if dry_run:
            print("[DRY RUN] Изменения не сохранены. Запусти с dry_run=False.")
        else:
            print(f"Обработано: {len(results)}")
        return {"enabled": True, "results": results}


if __name__ == "__main__":
    print("=" * 60)
    print("Тест Forced Learning (ТЕСТОВЫЙ)")
    print("=" * 60)
    print()

    # Принудительно включаем для теста
    fl = ForcedLearning(force=True)
    result = fl.analyze_all(dry_run=True)

    print()
    print("=" * 60)
    print("Forced Learning работает.")
    print("=" * 60)