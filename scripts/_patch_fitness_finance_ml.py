# G:\Romul\scripts\_patch_fitness_finance_ml.py
"""evolution_engine.fitness_finance → WorldModelML (XGBoost, не rule-based)."""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "evolution_engine.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4214f"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Проверка: WorldModelML уже используется?
if "WorldModelML" in text:
    print("SKIP: WorldModelML уже в evolution_engine")
    sys.exit(0)

# Найти блок fitness_finance (consistency через self.wm)
OLD = '''    def fitness_finance(self, h: Hypothesis) -> tuple[float, str]:
        consistency = 0.5
        if self.wm:
            try:
                pred = self.wm.predict(h.text, category="finance")
                if isinstance(pred, dict):
                    consistency = float(
                        pred.get("confidence",
                                 pred.get("score",
                                          pred.get("consistency", 0.5))))
                elif isinstance(pred, (int, float)):
                    consistency = float(pred)
            except Exception as e:
                print(f"[EvolutionEngine] wm.predict error: {e}")'''

NEW = '''    def fitness_finance(self, h: Hypothesis) -> tuple[float, str]:
        consistency = 0.5
        # V4.21.4: WorldModelML (XGBoost) приоритетнее rule-based
        try:
            from scripts.world_model_ml import WorldModelML
            if not hasattr(self, "_wm_ml"):
                self._wm_ml = WorldModelML()
                if not self._wm_ml.load():
                    print("[EvolutionEngine] WorldModelML not loaded — fallback на rule-based")
                    self._wm_ml = None
            if self._wm_ml is not None:
                pred = self._wm_ml.predict(h.text, category="finance")
                consistency = float(pred.get("confidence", 0.5))
                method = pred.get("method", "?")
                if method != "xgboost_regressor":
                    print(f"[EvolutionEngine] WorldModelML fallback: {method}")
        except Exception as e:
            print(f"[EvolutionEngine] WorldModelML error: {e}")
        # Fallback: rule-based WorldModel
        if consistency == 0.5 and self.wm:
            try:
                pred = self.wm.predict(h.text, category="finance")
                if isinstance(pred, dict):
                    consistency = float(
                        pred.get("confidence",
                                 pred.get("score",
                                          pred.get("consistency", 0.5))))
                elif isinstance(pred, (int, float)):
                    consistency = float(pred)
            except Exception as e:
                print(f"[EvolutionEngine] wm.predict error: {e}")'''

if OLD not in text:
    print("НЕТ СОВПАДЕНИЙ — показать текущий fitness_finance:")
    m = re.search(r"def fitness_finance.*?return.*?\n", text, re.DOTALL)
    if m:
        print(repr(m.group(0)[:800]))
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: fitness_finance → WorldModelML (XGBoost)")