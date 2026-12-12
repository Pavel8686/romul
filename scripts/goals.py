"""
goals.py — V3.26.2: Goal-Setting. Контейнер meta.
Управление целями Romul: добавление, прогресс, ежедневная сверка.
"""
import json
from pathlib import Path
from datetime import datetime


class GoalManager:
    """Менеджер целей Romul."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.goals_path = self.root / "containers" / "meta" / "goals.json"
        self.goals_path.parent.mkdir(parents=True, exist_ok=True)
        self.goals = {"goals": []}
        self._load()

    def _load(self):
        if self.goals_path.exists():
            try:
                with open(self.goals_path, "r", encoding="utf-8") as f:
                    self.goals = json.load(f)
            except Exception as e:
                print(f"  Goals: ошибка загрузки: {e}")
                self.goals = {"goals": []}

    def _save(self):
        with open(self.goals_path, "w", encoding="utf-8") as f:
            json.dump(self.goals, f, ensure_ascii=False, indent=2)

    def add(self, text, deadline=None):
        """Добавить цель. Возвращает id."""
        gid = "g_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:17]
        goal = {
            "id": gid,
            "text": text,
            "created": datetime.now().isoformat(),
            "deadline": deadline,
            "progress": 0.0,
            "status": "active",
        }
        self.goals["goals"].append(goal)
        self._save()
        return gid

    def list(self, status=None):
        """Список целей (опционально — по статусу)."""
        goals = self.goals.get("goals", [])
        if status:
            goals = [g for g in goals if g.get("status") == status]
        return goals

    def progress(self, goal_id, value):
        """Обновить прогресс (0..1)."""
        for g in self.goals.get("goals", []):
            if g["id"] == goal_id:
                g["progress"] = max(0.0, min(1.0, float(value)))
                if g["progress"] >= 1.0:
                    g["status"] = "done"
                self._save()
                return g
        return None

    def check_daily(self):
        """Ежедневная сверка: просроченные -> overdue, done остаются."""
        today = datetime.now().strftime("%Y-%m-%d")
        updated = 0
        for g in self.goals.get("goals", []):
            if g.get("status") != "active":
                continue
            dl = g.get("deadline")
            if dl and dl < today:
                g["status"] = "overdue"
                updated += 1
        if updated:
            self._save()
        return {"overdue": updated, "total": len(self.goals.get("goals", []))}

    def stats(self):
        goals = self.goals.get("goals", [])
        by_status = {}
        for g in goals:
            s = g.get("status", "active")
            by_status[s] = by_status.get(s, 0) + 1
        return {
            "total": len(goals),
            "by_status": by_status,
            "avg_progress": round(sum(g.get("progress", 0) for g in goals) / max(1, len(goals)), 3),
        }


if __name__ == "__main__":
    gm = GoalManager()
    print("Stats:", gm.stats())
    gid = gm.add("Тест: улучшить confidence до 0.9", deadline="2026-12-01")
    print(f"Added: {gid}")
    print("List:", gm.list())
    gm.progress(gid, 0.5)
    print("After progress:", gm.list())
    print("Check daily:", gm.check_daily())
