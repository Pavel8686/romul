from pathlib import Path

P = Path("scripts/self_learning.py")
src = P.read_text(encoding="utf-8")

OLD = '''    def _is_learnable(self, task, trials=2):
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

NEW = '''    def _is_learnable(self, task, trials=10):
        """v3.32-fix2: калибровка по доле успеха (learnability window).
        1-8 из 10 — зона роста; 0 — слишком сложно; 9-10 — слишком легко.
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
        return 1 <= n_ok <= 8
'''

if OLD not in src:
    print("NOT FOUND _is_learnable block")
    raise SystemExit(1)
src = src.replace(OLD, NEW, 1)
P.write_text(src, encoding="utf-8")
print("CALIBRATION v2 APPLIED")
