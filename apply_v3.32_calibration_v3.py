from pathlib import Path

P = Path("scripts/self_learning.py")
src = P.read_text(encoding="utf-8")

# 1) Убрать калибровку из _save_success (вернуть как было)
OLD_SAVE = '''    def _save_success(self, task, code):
        """Сохраняет успешный код."""
        # v3.32-fix: калибровка — сохраняем только нестабильно решаемые задачи
        if not self._is_learnable(task):
            print("  ⏭ Пропущено (too easy — Romul уже решает стабильно)")
            return
        doc = f"Задача: {task['task']}\\n\\nКод:\\n{code}"
'''
NEW_SAVE = '''    def _save_success(self, task, code):
        """Сохраняет успешный код."""
        doc = f"Задача: {task['task']}\\n\\nКод:\\n{code}"
'''

if OLD_SAVE not in src:
    print("NOT FOUND _save_success head")
    raise SystemExit(1)
src = src.replace(OLD_SAVE, NEW_SAVE, 1)

# 2) В _one_iteration — калибровка перед _save_success
OLD_ITER = '''            # 7. Сохранение
            self._save_success(task, final_code)
            self.stats_data["knowledge_added"] += 1
'''
NEW_ITER = '''            # 7. Калибровка + сохранение
            if self._is_learnable(task):
                self._save_success(task, final_code)
                self.stats_data["knowledge_added"] += 1
            else:
                print("  ⏭ Пропущено (too easy — Romul уже решает стабильно)")
'''

if OLD_ITER not in src:
    print("NOT FOUND _one_iteration save block")
    raise SystemExit(1)
src = src.replace(OLD_ITER, NEW_ITER, 1)

P.write_text(src, encoding="utf-8")
print("CALIBRATION MOVED + STATS FIXED")
