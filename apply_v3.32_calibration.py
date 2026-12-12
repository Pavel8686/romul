from pathlib import Path

P = Path("scripts/self_learning.py")
src = P.read_text(encoding="utf-8")

# 1) Вставить _is_learnable перед _save_success
MARKER = "    def _save_success(self, task, code):\n"
if MARKER not in src:
    print("NOT FOUND _save_success")
    raise SystemExit(1)

CALIBRATION_METHOD = '''    def _is_learnable(self, task, trials=2):
        """v3.32-fix: задача сохраняется, только если решается нестабильно.
        Возвращает True, если 1 из 2 попыток успешна (зона роста).
        0/2 — слишком сложно (в unknown), 2/2 — слишком легко (пропуск).
        """
        results = []
        task_text = task["task"] if isinstance(task, dict) else str(task)
        for _ in range(trials):
            try:
                r = self.code_gen.generate(task_text)
                c = r.get("code") if isinstance(r, dict) else r
                if not c:
                    results.append(False)
                    continue
                run = self.debugger.run_sandbox(c)
                results.append(bool(run.get("success")))
            except Exception:
                results.append(False)
        n_ok = sum(results)
        return n_ok == 1

'''

src = src.replace(MARKER, CALIBRATION_METHOD + MARKER, 1)

# 2) Вставить калибровку в начало _save_success
OLD_HEAD = '''    def _save_success(self, task, code):
        """Сохраняет успешный код."""
        doc = f"Задача: {task['task']}\\n\\nКод:\\n{code}"
'''
NEW_HEAD = '''    def _save_success(self, task, code):
        """Сохраняет успешный код."""
        # v3.32-fix: калибровка — сохраняем только нестабильно решаемые задачи
        if not self._is_learnable(task):
            print("  ⏭ Пропущено (too easy — Romul уже решает стабильно)")
            return
        doc = f"Задача: {task['task']}\\n\\nКод:\\n{code}"
'''

if OLD_HEAD not in src:
    print("NOT FOUND _save_success head")
    raise SystemExit(1)

src = src.replace(OLD_HEAD, NEW_HEAD, 1)

P.write_text(src, encoding="utf-8")
print("CALIBRATION PATCH APPLIED")
