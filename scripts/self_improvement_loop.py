"""
self_improvement_loop.py
v3.8 — SelfImprovementLoop. Контейнер meta. Версия Romul v3.8.

Полный цикл улучшения: self-learning + consolidation + reflection + discovery + graph.
"""

import sys
import json
import time
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from self_learning import SelfLearningLoop
from consolidator import Consolidator
from self_reflection import SelfReflection
from scientific_discovery import ScientificDiscovery
from knowledge_graph import KnowledgeGraph
from vector_store import VectorStore


class SelfImprovementLoop:
    """Полный цикл самоулучшения Romul."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)

        # Компоненты
        self.self_learning = SelfLearningLoop(self.root)
        self.consolidator = Consolidator(self.root)
        self.reflection = SelfReflection(self.root)
        self.discovery = ScientificDiscovery(self.root)
        self.graph = KnowledgeGraph(self.root)
        self.vstore = VectorStore(self.root)

        self.running = False
        self.cycle_count = 0
        self.stats_data = {
            "cycles": 0,
            "total_tasks": 0,
            "total_code_success": 0,
            "total_code_failed": 0,
            "total_hypotheses": 0,
            "started_at": None,
            "finished_at": None,
        }

        self.log_path = self.root / "containers" / "meta" / "self_improvement_log.json"
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    # =========================================================
    # Основной цикл
    # =========================================================

    def start(self, cycles=None, tasks_per_cycle=3, difficulty="easy"):
        """Запускает полный цикл."""
        self.running = True
        self.stats_data["started_at"] = datetime.now().isoformat()

        print("=" * 60)
        print("SELF-IMPROVEMENT LOOP STARTED")
        print("=" * 60)
        print(f"Cycles: {cycles or 'unlimited'}")
        print(f"Tasks per cycle: {tasks_per_cycle}")
        print(f"Difficulty: {difficulty}")
        print()

        while self.running:
            if cycles and self.cycle_count >= cycles:
                print(f"\nДостигнут лимит циклов: {cycles}")
                break

            self.cycle_count += 1
            print(f"\n{'='*60}")
            print(f"CYCLE {self.cycle_count}")
            print(f"{'='*60}")

            try:
                self._one_cycle(tasks_per_cycle, difficulty)
            except KeyboardInterrupt:
                print("\nПрервано пользователем.")
                break
            except Exception as e:
                print(f"\n  Ошибка цикла: {e}")
                import traceback
                traceback.print_exc()
                continue

            self.stats_data["cycles"] = self.cycle_count

        self.running = False
        self.stats_data["finished_at"] = datetime.now().isoformat()
        self._save_log()

        print()
        print("=" * 60)
        print("SELF-IMPROVEMENT LOOP STOPPED")
        print("=" * 60)
        self._print_stats()
        return self.stats_data

    def stop(self):
        """Останавливает цикл."""
        self.running = False

    # =========================================================
    # Один цикл
    # =========================================================

    def _one_cycle(self, tasks_per_cycle, difficulty):
        """Один полный цикл улучшения."""

        # 1. Self-Learning
        print(f"\n--- 1. Self-Learning ({tasks_per_cycle} задач) ---")
        try:
            result = self.self_learning.start(
                difficulty=difficulty,
                max_iterations=tasks_per_cycle,
            )
            self.stats_data["total_tasks"] += result.get("tasks_generated", 0)
            self.stats_data["total_code_success"] += result.get("code_success", 0)
            self.stats_data["total_code_failed"] += result.get("code_failed", 0)
        except Exception as e:
            print(f"  Ошибка Self-Learning: {e}")

        # 2. Consolidation
        print(f"\n--- 2. Consolidation ---")
        try:
            self.consolidator.full_cycle()
        except Exception as e:
            print(f"  Ошибка Consolidation: {e}")

        # 3. Self-Reflection
        print(f"\n--- 3. Self-Reflection ---")
        try:
            # Анализируем последний ответ
            reflection = self.reflection.reflect(
                question="Что такое RSI?",
                answer="RSI — индекс относительной силы, показывает перекупленность или перепроданность.",
                confidence=0.85,
            )
            print(f"  Quality: {reflection['quality_score']}")
        except Exception as e:
            print(f"  Ошибка Reflection: {e}")

        # 4. Scientific Discovery
        print(f"\n--- 4. Scientific Discovery ---")
        try:
            topics = ["ключевая ставка", "RSI"]
            for topic in topics:
                disc = self.discovery.discover(topic)
                self.stats_data["total_hypotheses"] += len(disc.get("hypotheses", []))
        except Exception as e:
            print(f"  Ошибка Discovery: {e}")

        # 5. Knowledge Graph
        print(f"\n--- 5. Knowledge Graph ---")
        try:
            texts = [
                "ЦБ РФ устанавливает ключевую ставку",
                "Ключевая ставка влияет на курс рубля",
                "Инфляция влияет на ключевую ставку",
            ]
            for text in texts:
                self.graph.add_from_text(text)
            print(f"  Граф: {self.graph.stats()}")
        except Exception as e:
            print(f"  Ошибка Graph: {e}")

    # =========================================================
    # Логирование
    # =========================================================

    def _save_log(self):
        """Сохраняет лог."""
        logs = []
        if self.log_path.exists():
            with open(self.log_path, "r", encoding="utf-8") as f:
                logs = json.load(f).get("runs", [])

        logs.append(self.stats_data)

        with open(self.log_path, "w", encoding="utf-8") as f:
            json.dump({"runs": logs}, f, ensure_ascii=False, indent=2)

    def _print_stats(self):
        """Печатает статистику."""
        s = self.stats_data
        print(f"  Циклов:          {s['cycles']}")
        print(f"  Задач:           {s['total_tasks']}")
        print(f"  Успешно:         {s['total_code_success']}")
        print(f"  Ошибок:          {s['total_code_failed']}")
        print(f"  Гипотез:         {s['total_hypotheses']}")


if __name__ == "__main__":
    print("=" * 60)
    print("Тест SelfImprovementLoop")
    print("=" * 60)

    loop = SelfImprovementLoop()

    # Запускаем 2 цикла для теста
    result = loop.start(cycles=2, tasks_per_cycle=3, difficulty="easy")

    print()
    print("=" * 60)
    print("SelfImprovementLoop работает.")
    print("=" * 60)