# _merge_v3262.py — V3.26.2: Goal-Setting
import ast
from pathlib import Path

ROOT = Path(".")
CHAT = ROOT / "scripts" / "chat.py"
GOALS = ROOT / "scripts" / "goals.py"
GOALS_JSON = ROOT / "containers" / "meta" / "goals.json"

# ===== 1. Создать goals.py =====
goals_src = '''"""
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
'''
GOALS.write_text(goals_src, encoding="utf-8")
print(f"goals.py: {len(goals_src)} bytes")
ast.parse(goals_src)
print("goals.py SYNTAX OK")

# ===== 2. Создать goals.json =====
GOALS_JSON.parent.mkdir(parents=True, exist_ok=True)
GOALS_JSON.write_text('{"goals": []}', encoding="utf-8")
print(f"goals.json: created")

# ===== 3. Правки chat.py =====
src = CHAT.read_text(encoding="utf-8")
lines = src.splitlines()
print(f"chat.py lines: {len(lines)}")

# Guards
assert 900 <= len(lines) <= 950, f"unexpected chat.py length: {len(lines)}"
assert lines[39].startswith("from adapter_trainer import AdapterTrainer"), f"40: {lines[39]!r}"
assert lines[82] == "        self.adapter_trainer = AdapterTrainer(self.root)", f"83: {lines[82]!r}"
assert 'elif cmd == "/reflection":' in lines[405], f"406: {lines[405]!r}"
assert 'chat.scheduler.add_job("inbox_scan", 300, _scan_with_log)' in lines[944], f"945: {lines[944]!r}"

# 1. Импорт после 40
import_block = ["from goals import GoalManager", ""]

# 2. __init__: после 83
init_block = ["        self.goals = GoalManager(self.root)  # V3.26.2"]

# 3. /goals после 410 (print Использование)
goals_cmd = [
    "",
    '        elif cmd == "/goals":',
    '            if not args or args[0] == "list":',
    '                goals = self.goals.list()',
    '                if not goals:',
    '                    print("  Целей нет.")',
    '                else:',
    '                    print(f"  Цели ({len(goals)}):")',
    '                    for g in goals:',
    '                        print(f"    [{g[\'status\']}] {g[\'id\']}: {g[\'text\'][:60]} (progress={g[\'progress\']}, deadline={g.get(\'deadline\')})")',
    '            elif args[0] == "add":',
    '                if len(args) < 2:',
    '                    print("Использование: /goals add <текст> [--deadline YYYY-MM-DD]")',
    '                    return',
    '                text = " ".join(args[1:])',
    '                deadline = None',
    '                if "--deadline" in args:',
    '                    idx = args.index("--deadline")',
    '                    deadline = args[idx + 1] if idx + 1 < len(args) else None',
    '                    text = " ".join(args[1:idx])',
    '                gid = self.goals.add(text, deadline=deadline)',
    '                print(f"  Цель добавлена: {gid}")',
    '            elif args[0] == "progress":',
    '                if len(args) < 3:',
    '                    print("Использование: /goals progress <id> <0..1>")',
    '                    return',
    '                try:',
    '                    g = self.goals.progress(args[1], float(args[2]))',
    '                except ValueError:',
    '                    print("  Прогресс должен быть числом 0..1")',
    '                    return',
    '                if g:',
    '                    print(f"  Прогресс: {g[\'progress\']}, статус: {g[\'status\']}")',
    '                else:',
    '                    print(f"  Цель {args[1]} не найдена")',
    '            elif args[0] == "stats":',
    '                print(f"  Статистика целей: {self.goals.stats()}")',
    '            else:',
    '                print("Использование: /goals [list | add | progress | stats]")',
]

# 4. scheduler add_job после 945
sched_block = ['        chat.scheduler.add_job("check_goals", 86400, chat.goals.check_daily)  # V3.26.2']

# Собрать
new = []
new += lines[:40]           # 1-40
new += import_block         # + import
new += lines[40:83]         # 41-83
new += init_block           # + self.goals
new += lines[83:410]        # 84-410
new += goals_cmd            # + /goals
new += lines[410:945]       # 411-945
new += sched_block          # + check_goals
new += lines[945:]          # 946-end

print(f"new chat.py lines: {len(new)}")
assert 970 <= len(new) <= 1030, f"unexpected new length: {len(new)}"

# Backup
bak = CHAT.with_suffix(".py.bak_before_v3262")
bak.write_text(src, encoding="utf-8")
print(f"backup: {bak}")

# Write
new_src = "\n".join(new) + "\n"
CHAT.write_text(new_src, encoding="utf-8")
print("written")

# Verify
ast.parse(new_src)
print("chat.py SYNTAX OK")
