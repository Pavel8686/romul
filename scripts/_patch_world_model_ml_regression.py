# G:\Romul\scripts\_patch_world_model_ml_regression.py
"""WorldModelML: XGBRegressor (magnitude) вместо XGBClassifier (direction)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "world_model_ml.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4214r"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# 1. _make_features: label -> next_ret (регрессия)
OLD_LABEL = '''        # Labels: direction (next day)
        next_ret = df["price"].pct_change(1).shift(-1)
        df["label"] = np.where(next_ret > 0.003, 2,
                       np.where(next_ret < -0.003, 0, 1))
        return df.dropna().reset_index(drop=True)'''
NEW_LABEL = '''        # Labels: next_ret (регрессия, magnitude)
        next_ret = df["price"].pct_change(1).shift(-1)
        df["label"] = next_ret
        return df.dropna().reset_index(drop=True)'''
if OLD_LABEL in text:
    text = text.replace(OLD_LABEL, NEW_LABEL, 1)
    print("  FIX1: label → next_ret (регрессия)")
else:
    print("  WARN1: label не найден")

# 2. train: XGBClassifier -> XGBRegressor
OLD_TRAIN = '''        self.model = xgb.XGBClassifier(
            n_estimators=100, max_depth=4, learning_rate=0.1,
            objective="multi:softmax", num_class=3, eval_metric="mlogloss",
            random_state=42, verbosity=0,
        )'''
NEW_TRAIN = '''        self.model = xgb.XGBRegressor(
            n_estimators=100, max_depth=4, learning_rate=0.1,
            objective="reg:squarederror", eval_metric="rmse",
            random_state=42, verbosity=0,
        )'''
if OLD_TRAIN in text:
    text = text.replace(OLD_TRAIN, NEW_TRAIN, 1)
    print("  FIX2: XGBClassifier → XGBRegressor")
else:
    print("  WARN2: XGBClassifier не найден")

# 3. Метрики: y → float, accuracy → mae/r2
OLD_METRICS = '''        y_tr, y_te = y[:split], y[split:]

        self.model = xgb.XGBRegressor('''
# уже в NEW_TRAIN
if OLD_METRICS in text:
    pass

# Заменить "from sklearn.metrics import accuracy_score, mean_absolute_error"
OLD_SK = '''        from sklearn.metrics import accuracy_score, mean_absolute_error
        y_pred = self.model.predict(X_te)
        acc = float(accuracy_score(y_te, y_pred))
        mae = float(mean_absolute_error(y_te, y_pred))'''
NEW_SK = '''        from sklearn.metrics import mean_absolute_error, mean_squared_error
        y_pred = self.model.predict(X_te)
        mae = float(mean_absolute_error(y_te, y_pred))
        rmse = float(mean_squared_error(y_te, y_pred) ** 0.5)'''
if OLD_SK in text:
    text = text.replace(OLD_SK, NEW_SK, 1)
    print("  FIX3: accuracy → mae/rmse")

# 4. label_distribution → не нужно для регрессии
OLD_DIST = '''            "label_distribution": {self.label_names[i]: int((y == i).sum())
                                   for i in range(3)},
        }'''
NEW_DIST = '''            "label_distribution": "regression (next_ret)",
        }'''
if OLD_DIST in text:
    text = text.replace(OLD_DIST, NEW_DIST, 1)
    print("  FIX4: label_distribution → regression")

# 5. y = df["label"].values.astype(np.float32)
OLD_Y = '        y = feats["label"].values.astype(np.int32)'
NEW_Y = '        y = feats["label"].values.astype(np.float32)'
if OLD_Y in text:
    text = text.replace(OLD_Y, NEW_Y, 1)
    print("  FIX5: y → float32")

# 6. Заменить "self.label_names = ["DOWN", "FLAT", "UP"]" → magnitude
OLD_LABELS = '        self.label_names = ["DOWN", "FLAT", "UP"]'
NEW_LABELS = '        self.label_names = ["DOWN", "FLAT", "UP"]  # не используется для регрессии'
if OLD_LABELS in text:
    text = text.replace(OLD_LABELS, NEW_LABELS, 1)
    print("  FIX6: label_names — не используется")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: world_model_ml — регрессия (next_ret)")