"""
consolidator.py
Блок 12 + B3.5 — Консолидация. Контейнер consolidation.

Цикл суток: день/вечер/ночь/утро.
- День: сбор знаний.
- Вечер: проверка противоречий.
- Ночь: смесь 30/70, дообучение адаптеров, Retrospection, регрессионные тесты.
- Утро: очистка, prune, архивация, архивация unknown.

ЯДРО НЕ ОБУЧАЕТСЯ. Только адаптеры и блоки.
"""

import json
import random
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from memory import Memory
from links_manager import LinksManager
from salience import Salience
from retrospection import Retrospection
from unknown_memory import UnknownMemory


class Consolidator:
    """Цикл консолидации Romul."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.path = self.root / "containers" / "consolidation"
        self.logs_path = self.path / "logs"
        self.memory = Memory(self.root)
        self.links_mgr = LinksManager(self.root)
        self.links_mgr.load()  # ← ЗАГРУЖАЕМ СВЯЗИ
        self.salience = Salience()
        self.retrospection = Retrospection(self.root)
        self.unknown = UnknownMemory(self.root)

        self.new_knowledge_ratio = 0.3
        self.old_knowledge_ratio = 0.7
        self.importance_archive_threshold = 0.2
        self.weak_link_threshold = 0.1

    # =========================================================
    # Логирование
    # =========================================================

    def _log(self, phase, message):
        """Пишет строку в лог фазы."""
        self.logs_path.mkdir(parents=True, exist_ok=True)
        log_file = self.logs_path / f"{phase}.log"
        line = f"[{datetime.now().isoformat()}] {message}\n"
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(line)
        print(f"  {message}")

    # =========================================================
    # ФАЗА 1. ДЕНЬ — сбор
    # =========================================================

    def day_phase(self):
        """Сбор знаний: сколько в working, сколько всего."""
        print("=" * 60)
        print("ФАЗА 1. ДЕНЬ — сбор знаний")
        print("=" * 60)

        stats = self.memory.stats()
        working_count = stats.get("working", {}).get("count", 0)
        total = stats.get("total", 0)
        unknown_stats = self.unknown.stats()

        self._log("day", f"Working memory: {working_count} записей")
        self._log("day", f"Всего записей в памяти: {total}")
        self._log("day", f"Unknown: {unknown_stats['pending']} pending, "
                          f"{unknown_stats['resolved']} resolved")

        return {
            "phase": "day",
            "working_count": working_count,
            "total_memory": total,
            "unknown_pending": unknown_stats["pending"],
            "timestamp": datetime.now().isoformat(),
        }

    # =========================================================
    # ФАЗА 2. ВЕЧЕР — проверка противоречий
    # =========================================================

    def evening_phase(self):
        """Проверка новых знаний на противоречия с semantic."""
        print()
        print("=" * 60)
        print("ФАЗА 2. ВЕЧЕР — проверка противоречий")
        print("=" * 60)

        working = self.memory.list_all("working")
        semantic = self.memory.list_all("semantic")

        conflicts = []
        for w in working:
            for s in semantic:
                if self._conflicts(w["content"], s["content"]):
                    conflicts.append({
                        "new": w["id"],
                        "old": s["id"],
                        "new_content": w["content"],
                        "old_content": s["content"],
                    })

        self._log("evening", f"Проверено: {len(working)} новых, {len(semantic)} старых")
        self._log("evening", f"Найдено противоречий: {len(conflicts)}")

        for c in conflicts:
            self._log("evening", f"  Конфликт: '{c['new_content']}' vs '{c['old_content']}'")

        return {
            "phase": "evening",
            "conflicts_count": len(conflicts),
            "conflicts": conflicts,
        }

    def _conflicts(self, text1, text2):
        """Простая проверка противоречий."""
        t1 = text1.lower().strip()
        t2 = text2.lower().strip()
        if t1 == "не " + t2 or t2 == "не " + t1:
            return True
        return False

    # =========================================================
    # ФАЗА 3. НОЧЬ — консолидация
    # =========================================================

    def night_phase(self):
        """Смесь 30% новых + 70% старых, дообучение, Retrospection."""
        print()
        print("=" * 60)
        print("ФАЗА 3. НОЧЬ — консолидация")
        print("=" * 60)

        working = self.memory.list_all("working")
        episodic = self.memory.list_all("episodic")
        semantic = self.memory.list_all("semantic")

        new = working
        old = episodic + semantic

        n_new = int(len(new) * self.new_knowledge_ratio)
        n_old = int(len(old) * self.old_knowledge_ratio)

        sample_new = random.sample(new, min(n_new, len(new))) if new else []
        sample_old = random.sample(old, min(n_old, len(old))) if old else []

        self._log("night", f"Новых (30%): {len(sample_new)}")
        self._log("night", f"Старых (70%): {len(sample_old)}")

        # Promotion: working → episodic для важных
        promoted = 0
        for w in working:
            if w["importance"] > 0.5:
                self.memory.promote(w["id"], "working", "episodic")
                promoted += 1

        self._log("night", f"Promoted working → episodic: {promoted}")

        # Усиление связей, использованных днём
        strengthened = 0
        for link in self.links_mgr.links:
            if link.age_days() < 1:
                link.strengthen(alpha=0.02)
                strengthened += 1

        self._log("night", f"Усилено связей (age < 1d): {strengthened}")

        # Регрессионный тест
        regression_ok = self._regression_test()
        self._log("night", f"Регрессионный тест: {'пройден' if regression_ok else 'ПРОВАЛЕН'}")

        # Сохраняем изменения
        self.links_mgr.save()

        # Retrospection: возвращаемся к unknown-записям
        print()
        print("  Retrospection (возврат к неизвестным)...")
        retro_result = self.retrospection.analyze_all()
        self._log("night", f"Retrospection: разрешено {retro_result['resolved']} "
                          f"из {retro_result['total']}")

        return {
            "phase": "night",
            "sample_new": len(sample_new),
            "sample_old": len(sample_old),
            "promoted": promoted,
            "strengthened": strengthened,
            "regression_ok": regression_ok,
            "retrospection": retro_result,
        }

    def _regression_test(self):
        """Проверяет целостность семантических знаний."""
        semantic = self.memory.list_all("semantic")
        for s in semantic:
            if "content" not in s or "importance" not in s:
                return False
        return True

    # =========================================================
    # ФАЗА 4. УТРО — очистка
    # =========================================================

    def morning_phase(self):
        """Очистка: prune слабых, архивация, архивация unknown."""
        print()
        print("=" * 60)
        print("ФАЗА 4. УТРО — очистка")
        print("=" * 60)

        self.links_mgr.load()
        decayed = self.links_mgr.decay_all(factor=0.99)
        self._log("morning", f"Затухание применено к {decayed} связям")

        weak = self.links_mgr.prune_weak(threshold=self.weak_link_threshold, dry_run=True)
        self._log("morning", f"Слабых связей найдено: {len(weak)}")

        if weak:
            self.links_mgr.prune_weak(threshold=self.weak_link_threshold, dry_run=False)
            self.links_mgr.save()
            self._log("morning", f"Слабые связи удалены, links сохранены")

        archived = self.memory.archive_weak(dry_run=True)
        self._log("morning", f"Кандидатов на архивацию: {len(archived)}")

        self.salience.reset()
        self._log("morning", "Salience сброшен")

        # Архивация старых unknown
        archived_unknown = self.unknown.archive_old(days=30)
        self._log("morning", f"Архивировано unknown: {archived_unknown}")

        return {
            "phase": "morning",
            "decayed": decayed,
            "weak_found": len(weak),
            "weak_removed": len(weak),
            "archive_candidates": len(archived),
            "unknown_archived": archived_unknown,
        }

    # =========================================================
    # Полный цикл
    # =========================================================

    def full_cycle(self):
        """Прогоняет все 4 фазы подряд."""
        print()
        print("★" * 60)
        print("ПОЛНЫЙ ЦИКЛ КОНСОЛИДАЦИИ ROMUL")
        print("★" * 60)

        results = {
            "started": datetime.now().isoformat(),
            "day":     self.day_phase(),
            "evening": self.evening_phase(),
            "night":   self.night_phase(),
            "morning": self.morning_phase(),
        }
        results["finished"] = datetime.now().isoformat()

        print()
        print("★" * 60)
        print("ЦИКЛ ЗАВЕРШЁН. Romul готов к новому дню.")
        print("★" * 60)

        return results


# ============================================================
# Тестирование
# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print("Тест консолидации Romul (с Retrospection)")
    print("=" * 60)

    c = Consolidator()

    n = c.links_mgr.load()
    print(f"Загружено связей: {n}")
    print()

    results = c.full_cycle()

    report_path = c.logs_path / f"cycle_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print()
    print(f"Отчёт: {report_path}")