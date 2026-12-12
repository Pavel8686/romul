# G:\Romul\scripts\_patch_world_model_ml_predict.py
"""world_model_ml.predict: XGBRegressor (float, нет predict_proba)."""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "world_model_ml.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4214p"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Заменить блок от "X_last = ..." до "return {" в predict
m = re.search(
    r"(        X_last = feats\[self\.feature_names\]\.iloc\[-1:\]\.values\.astype\(np\.float32\)\n)"
    r"(.*?)"
    r"(        return \{)",
    text, re.DOTALL,
)
if not m:
    print("ERROR: не найден блок predict")
    sys.exit(1)

NEW_MIDDLE = '''        pred_value = float(self.model.predict(X_last)[0])
        pred_label = "UP" if pred_value > 0 else "DOWN"
        # "confidence" — уверенность в magnitude (0..1)
        ml_confidence = float(min(1.0, abs(pred_value) / 0.02))

        # Согласованность с текстом
        text_lower = statement.lower()
        action_text = None
        if any(w in text_lower for w in ["растёт", "растет", "рост", "увеличен", "повышен"]):
            action_text = "up"
        elif any(w in text_lower for w in ["падает", "снижен", "уменьшен", "падение"]):
            action_text = "down"

        ml_action = "up" if pred_value > 0 else "down"
        if action_text:
            consistency = 1.0 if action_text == ml_action else 0.3
        else:
            consistency = 0.5

'''

text = text[:m.start(2)] + NEW_MIDDLE + text[m.end(2):]

# Заменить словарь return — убрать proba, добавить pred_value
OLD_RET = '''        return {
            "confidence": round(consistency, 4),
            "ml_confidence": round(confidence, 4),
            "ml_prediction": pred_label,
            "text_action": action_text,
            "method": "xgboost",
        }'''
NEW_RET = '''        return {
            "confidence": round(consistency, 4),
            "ml_confidence": round(ml_confidence, 4),
            "ml_pred_value": round(pred_value, 6),
            "ml_prediction": pred_label,
            "text_action": action_text,
            "method": "xgboost_regressor",
        }'''
if OLD_RET in text:
    text = text.replace(OLD_RET, NEW_RET, 1)
    print("  FIX: return — ml_pred_value, ml_confidence")
else:
    print("  WARN: return блок не найден — пришли вывод predict")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: predict → XGBRegressor (float)")