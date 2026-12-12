# G:\Romul\scripts\_patch_world_model_ml_return.py
"""world_model_ml: убрать acc, исправить load() на XGBRegressor."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "world_model_ml.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4214r2"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

changes = 0

# FIX1: return — убрать acc, добавить rmse
OLD_RET = '''        return {
            "success": True,
            "n_train": int(split), "n_test": int(n - split),
            "accuracy": round(acc, 4), "mae": round(mae, 4), "r2": round(r2, 4),
            "feature_names": self.feature_names,
            "label_distribution": "regression (next_ret)",
        }'''
NEW_RET = '''        return {
            "success": True,
            "n_train": int(split), "n_test": int(n - split),
            "mae": round(mae, 4), "rmse": round(rmse, 4), "r2": round(r2, 4),
            "feature_names": self.feature_names,
            "label_distribution": "regression (next_ret)",
        }'''
if OLD_RET in text:
    text = text.replace(OLD_RET, NEW_RET, 1)
    changes += 1
    print("  FIX1: return — mae/rmse (acc убран)")
else:
    print("  WARN1: return блок не найден")
    # Fallback: заменить отдельные строки
    text = text.replace('"accuracy": round(acc, 4), "mae": round(mae, 4), "r2": round(r2, 4),',
                        '"mae": round(mae, 4), "rmse": round(rmse, 4), "r2": round(r2, 4),')
    print("  Fallback: заменил 'accuracy: acc' на 'mae/rmse'")

# FIX2: load() — XGBClassifier -> XGBRegressor
OLD_LOAD = '''        self.model = xgb.XGBClassifier()
        self.model.load_model(str(self.model_path))'''
NEW_LOAD = '''        self.model = xgb.XGBRegressor()
        self.model.load_model(str(self.model_path))'''
if OLD_LOAD in text:
    text = text.replace(OLD_LOAD, NEW_LOAD, 1)
    changes += 1
    print("  FIX2: load() — XGBRegressor")
else:
    print("  WARN2: load() не найден")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print(f"OK: {changes} замен применено")