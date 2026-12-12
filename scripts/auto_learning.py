"""
auto_learning.py
v3.0 — Auto-training. Контейнер consolidation. Версия Romul v3.0.

Событийные триггеры + каскад дообучения + повторное хранение.
"""

import sys
import json
from pathlib import Path
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).resolve().parent))

from consolidator import Consolidator
from retrospection import Retrospection
from unknown_memory import UnknownMemory


class ConsolidationTrigger:
    """Триггеры для запуска консолидации."""

    THRESHOLDS = {
        "new_knowledge": 10,
        "unknown_growth": 20,
        "feedback_accumulated": 5,
        "hours_elapsed": 24,
    }

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.state_path = self.root / "containers" / "consolidation" / "trigger_state.json"
        self.state = self._load_state()

    def _load_state(self):
        """Загружает состояние триггеров."""
        if self.state_path.exists():
            with open(self.state_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {
            "last_run": datetime.now().isoformat(),
            "new_chunks_since_last": 0,
            "unknown_since_last": 0,
            "feedback_since_last": 0,
        }

    def _save_state(self):
        """Сохраняет состояние."""
        with open(self.state_path, "w", encoding="utf-8") as f:
            json.dump(self.state, f, ensure_ascii=False, indent=2)

    def check(self, unknown_count, feedback_count):
        """Проверяет триггеры. Возвращает список сработавших."""
        triggered = []

        # 1. new_knowledge
        if self.state["new_chunks_since_last"] >= self.THRESHOLDS["new_knowledge"]:
            triggered.append("new_knowledge")

        # 2. unknown_growth
        if unknown_count >= self.THRESHOLDS["unknown_growth"]:
            triggered.append("unknown_growth")

        # 3. feedback_accumulated
        if feedback_count >= self.THRESHOLDS["feedback_accumulated"]:
            triggered.append("feedback_accumulated")

        # 4. time_elapsed
        last_run = datetime.fromisoformat(self.state["last_run"])
        hours = (datetime.now() - last_run).total_seconds() / 3600
        if hours >= self.THRESHOLDS["hours_elapsed"]:
            triggered.append("time_elapsed")

        return triggered

    def reset(self):
        """Сбрасывает счётчики после консолидации."""
        self.state["last_run"] = datetime.now().isoformat()
        self.state["new_chunks_since_last"] = 0
        self.state["unknown_since_last"] = 0
        self.state["feedback_since_last"] = 0
        self._save_state()

    def increment_chunks(self, n=1):
        self.state["new_chunks_since_last"] += n
        self._save_state()

    def increment_feedback(self, n=1):
        self.state["feedback_since_last"] += n
        self._save_state()


class UnknownEscalator:
    """Эскалация unknown-записей по уровням."""

    LEVELS = ["level_1", "level_2", "level_3", "level_4"]

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.unknown_dir = self.root / "containers" / "memory" / "unknown"

    def escalate(self, mem_id, from_level, to_level):
        """Перемещает запись на следующий уровень."""
        src = self.unknown_dir / from_level / f"{mem_id}.json"
        dst = self.unknown_dir / to_level / f"{mem_id}.json"

        if not src.exists():
            return False

        # Читаем, обновляем уровень, сохраняем
        with open(src, "r", encoding="utf-8") as f:
            record = json.load(f)

        record["level"] = to_level
        record["escalated_at"] = datetime.now().isoformat()

        with open(dst, "w", encoding="utf-8") as f:
            json.dump(record, f, ensure_ascii=False, indent=2)

        src.unlink()
        return True

    def determine_level(self, retries):
        """Определяет уровень по числу retries."""
        if retries < 3:
            return "level_1"
        elif retries < 6:
            return "level_2"
        elif retries < 9:
            return "level_3"
        else:
            return "level_4"

    def auto_escalate_all(self):
        """Автоматически эскалирует все записи."""
        escalated = 0
        for level in self.LEVELS:
            level_dir = self.unknown_dir / level
            if not level_dir.exists():
                continue
            for path in level_dir.glob("mem_*.json"):
                with open(path, "r", encoding="utf-8") as f:
                    record = json.load(f)
                current_level = self.determine_level(record.get("retries", 0))
                if current_level != level:
                    self.escalate(record["id"], level, current_level)
                    escalated += 1
        return escalated

    def stats(self):
        """Статистика по уровням."""
        result = {}
        for level in self.LEVELS + ["archive"]:
            level_dir = self.unknown_dir / level
            if level_dir.exists():
                result[level] = len(list(level_dir.glob("mem_*.json")))
            else:
                result[level] = 0
        return result


class AutoLearningPipeline:
    """Автоматический цикл обучения."""

    MAX_LORA_ITERATIONS = 3

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.consolidator = Consolidator(self.root)
        self.retrospection = Retrospection(self.root)
        self.unknown = UnknownMemory(self.root)
        self.trigger = ConsolidationTrigger(self.root)
        self.escalator = UnknownEscalator(self.root)
        # V3.22: авто-переобучение LoRA
        from adapter_trainer import AdapterTrainer
        self.adapter_trainer = AdapterTrainer(self.root)
        # V3.23.3: восстанавливаем last_lora_check из state (переживает перезапуск)
        self._last_lora_check = self.adapter_trainer.get_last_lora_check()

    def run_cycle(self, force=False):
        """Один цикл автообучения."""
        print("=" * 60)
        print("AUTO-LEARNING CYCLE")
        print("=" * 60)

        # 1. Проверка триггеров
        unknown_pending = len(self.unknown.list_all(status="pending"))
        feedback_count = self._count_feedback()

        triggered = self.trigger.check(unknown_pending, feedback_count)

        if not triggered and not force:
            print(f"  Триггеры не сработали (unknown={unknown_pending})")
            return {"status": "idle", "triggers": []}

        print(f"  Сработали триггеры: {triggered}")
        print()

        # 2. Консолидация
        print("--- Consolidation ---")
        consolidation_result = self.consolidator.full_cycle()
        print()

        # 3. Retrospection
        print("--- Retrospection ---")
        retro_result = self.retrospection.analyze_all()
        print(f"  Разрешено: {retro_result['resolved']}")

        # 4. Каскад LoRA (если unknown не уменьшились)
        lora_iterations = 0
        if retro_result["resolved"] == 0 and unknown_pending > 0:
            for i in range(self.MAX_LORA_ITERATIONS):
                lora_iterations += 1
                print()
                print(f"--- LoRA Iteration {i+1}/{self.MAX_LORA_ITERATIONS} ---")
                print(f"  Unknown не разрешены. Запуск LoRA...")

                escalated = self.escalator.auto_escalate_all()
                print(f"  Эскалировано: {escalated}")

                print(f"  LoRA fine-tune на {unknown_pending} unknown...")
                print(f"  (CPU: пропущено для демо)")

                print(f"  Повторная Retrospection...")
                retro2 = self.retrospection.analyze_all()
                print(f"  Разрешено: {retro2['resolved']}")

                if retro2["resolved"] > 0:
                    break

        # 5. Сброс триггеров
        self.trigger.reset()

        # =========================================================
        # V3.22: авто-переобучение LoRA при росте chunks (не чаще раза в час)
        # =========================================================
        lora_result = None
        now = datetime.now()
        should_check = (
            force
            or self._last_lora_check is None
            or (now - self._last_lora_check).total_seconds() > 3600
        )
        if should_check:
            print()
            print("--- V3.22: LoRA auto-retrain check ---")
            try:
                lora_result = self.adapter_trainer.check_all(force=False)
                self._last_lora_check = now
                # V3.23.3: сохраняем в state
                self.adapter_trainer.set_last_lora_check(now.isoformat())
            except Exception as e:
                print(f"  ⚠️ Ошибка check_all: {e}")
                lora_result = {"error": str(e)}
        else:
            print(f"\n  [V3.22] check_all пропущен (не прошло часа)")

        # 6. Статистика
        escalator_stats = self.escalator.stats()

        print()
        print("=" * 60)
        print("AUTO-LEARNING CYCLE FINISHED")
        print("=" * 60)
        print(f"  Триггеры:          {triggered}")
        print(f"  LoRA итераций:     {lora_iterations}")
        print(f"  Unknown по уровням: {escalator_stats}")

        return {
            "status": "completed",
            "triggers": triggered,
            "lora_iterations": lora_iterations,
            "lora_auto_retrain": lora_result,   # V3.22
            "escalation": escalator_stats,
            "timestamp": datetime.now().isoformat(),
        }

    def _count_feedback(self):
        """Считает feedback за период."""
        feedback_path = self.root / "containers" / "memory" / "feedback_log.json"
        if not feedback_path.exists():
            return 0
        with open(feedback_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return len(data.get("entries", []))


if __name__ == "__main__":
    print("=" * 60)
    print("Тест AutoLearningPipeline")
    print("=" * 60)

    pipeline = AutoLearningPipeline()

    # Тест 1: триггеры
    print("\n--- Тест 1: Проверка триггеров ---")
    pipeline.trigger.increment_chunks(15)
    unknown_pending = len(pipeline.unknown.list_all(status="pending"))
    triggered = pipeline.trigger.check(unknown_pending, 0)
    print(f"  Unknown: {unknown_pending}")
    print(f"  Триггеры: {triggered}")

    # Тест 2: эскалация
    print("\n--- Тест 2: Эскалация ---")
    stats_before = pipeline.escalator.stats()
    print(f"  До: {stats_before}")

    pipeline.escalator.auto_escalate_all()

    stats_after = pipeline.escalator.stats()
    print(f"  После: {stats_after}")

    # Тест 3: полный цикл (force=True, чтобы не ждать триггеров)
    print("\n--- Тест 3: Полный цикл (force) ---")
    result = pipeline.run_cycle(force=True)
    print(f"\n  Результат: {result}")

    print()
    print("=" * 60)
    print("AutoLearningPipeline работает.")
    print("=" * 60)