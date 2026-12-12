# G:\Romul\scripts\_write_world_model_ml.py
"""Создаёт scripts/world_model_ml.py — WorldModelML (XGBoost на finance)."""
from pathlib import Path

CONTENT = r'''# G:\Romul\scripts\world_model_ml.py
"""WorldModelML — XGBoost на finance-данных.

Предсказание "если X, то Y" через ML, а не rule-based.

Данные: data/finance.db (prices: USD/RUB, 1235 дней).
Признаки: returns (1, 5, 10), volatility, SMA20, SMA50, RSI, MACD.
Цель: direction (UP / DOWN / FLAT).
"""
from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

_ROOT = r"G:\Romul"
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

try:
    import xgboost as xgb
    HAS_XGB = True
except ImportError:
    HAS_XGB = False
    print("[WorldModelML] xgboost не установлен (pip install xgboost)")


class WorldModelML:
    """XGBoost: predict direction (UP / DOWN / FLAT) по финансовым признакам."""

    def __init__(self, db_path: str = "data/finance.db", model_path: str = "models/v4.21/world_model_ml.json"):
        self.db_path = Path(_ROOT) / db_path
        self.model_path = Path(_ROOT) / model_path
        self.model: Optional[object] = None
        self.feature_names: list[str] = []
        self.label_names = ["DOWN", "FLAT", "UP"]

    def _load_prices(self, ticker: str = "USD/RUB", limit: int = 2000) -> pd.DataFrame:
        """Загрузить цены из finance.db (price > 0)."""
        if not self.db_path.exists():
            print(f"[WorldModelML] БД не найдена: {self.db_path}")
            return pd.DataFrame()
        conn = sqlite3.connect(str(self.db_path))
        try:
            df = pd.read_sql_query(
                f"SELECT timestamp, price FROM prices "
                f"WHERE ticker = ? AND price > 0 "
                f"ORDER BY timestamp LIMIT {limit}",
                conn, params=(ticker,),
            )
        finally:
            conn.close()
        if df.empty:
            return df
        df["timestamp"] = pd.to_datetime(df["timestamp"], format="ISO8601", errors="coerce")
        df = df.dropna(subset=["timestamp"]).sort_values("timestamp").reset_index(drop=True)
        return df

    def _make_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Признаки: returns, volatility, SMA20/50, RSI, MACD."""
        if df.empty or len(df) < 30:
            return pd.DataFrame()
        df = df.copy()
        df["ret_1"] = df["price"].pct_change(1)
        df["ret_5"] = df["price"].pct_change(5)
        df["ret_10"] = df["price"].pct_change(10)
        df["vol_10"] = df["ret_1"].rolling(10).std()
        df["sma20"] = df["price"].rolling(20).mean()
        df["sma50"] = df["price"].rolling(50).mean()
        df["sma20_dist"] = (df["price"] - df["sma20"]) / df["sma20"]
        df["sma50_dist"] = (df["price"] - df["sma50"]) / df["sma50"]
        # RSI (14)
        delta = df["price"].diff()
        gain = delta.clip(lower=0).rolling(14).mean()
        loss = (-delta.clip(upper=0)).rolling(14).mean()
        rs = gain / (loss + 1e-9)
        df["rsi"] = 100 - 100 / (1 + rs)
        # MACD
        ema12 = df["price"].ewm(span=12).mean()
        ema26 = df["price"].ewm(span=26).mean()
        df["macd"] = ema12 - ema26
        df["macd_signal"] = df["macd"].ewm(span=9).mean()
        # Labels: direction (next day)
        next_ret = df["price"].pct_change(1).shift(-1)
        df["label"] = np.where(next_ret > 0.003, 2,
                       np.where(next_ret < -0.003, 0, 1))
        return df.dropna().reset_index(drop=True)

    def train(self, ticker: str = "USD/RUB") -> dict:
        """Обучить XGBoost на finance-данных."""
        if not HAS_XGB:
            return {"success": False, "error": "xgboost not installed"}

        df = self._load_prices(ticker)
        if df.empty:
            return {"success": False, "error": "no prices"}
        feats = self._make_features(df)
        if feats.empty:
            return {"success": False, "error": "no features (len < 30)"}

        self.feature_names = ["ret_1", "ret_5", "ret_10", "vol_10",
                              "sma20_dist", "sma50_dist", "rsi", "macd", "macd_signal"]
        X = feats[self.feature_names].values.astype(np.float32)
        y = feats["label"].values.astype(np.int32)

        # Train/test split 80/20
        n = len(X)
        split = int(n * 0.8)
        X_tr, X_te = X[:split], X[split:]
        y_tr, y_te = y[:split], y[split:]

        self.model = xgb.XGBClassifier(
            n_estimators=100, max_depth=4, learning_rate=0.1,
            objective="multi:softmax", num_class=3, eval_metric="mlogloss",
            random_state=42, verbosity=0,
        )
        self.model.fit(X_tr, y_tr, eval_set=[(X_te, y_te)], verbose=False)

        # Метрики
        from sklearn.metrics import accuracy_score, mean_absolute_error
        y_pred = self.model.predict(X_te)
        acc = float(accuracy_score(y_te, y_pred))
        mae = float(mean_absolute_error(y_te, y_pred))
        # R²
        ss_res = float(((y_te - y_pred) ** 2).sum())
        ss_tot = float(((y_te - y_te.mean()) ** 2).sum())
        r2 = 1 - ss_res / (ss_tot + 1e-9)

        os.makedirs(self.model_path.parent, exist_ok=True)
        self.model.save_model(str(self.model_path))
        print(f"[WorldModelML] saved: {self.model_path}")

        return {
            "success": True,
            "n_train": int(split), "n_test": int(n - split),
            "accuracy": round(acc, 4), "mae": round(mae, 4), "r2": round(r2, 4),
            "feature_names": self.feature_names,
            "label_distribution": {self.label_names[i]: int((y == i).sum())
                                   for i in range(3)},
        }

    def load(self) -> bool:
        """Загрузить модель (если есть)."""
        if not HAS_XGB or not self.model_path.exists():
            return False
        self.model = xgb.XGBClassifier()
        self.model.load_model(str(self.model_path))
        self.feature_names = ["ret_1", "ret_5", "ret_10", "vol_10",
                              "sma20_dist", "sma50_dist", "rsi", "macd", "macd_signal"]
        return True

    def predict(self, statement: str, category: str = "finance") -> dict:
        """Предсказание по тексту (rule-based + ML).

        Для гипотезы-текста: ML predict на последних данных + "согласованность" с гипотезой.
        Для прямой цитаты (например, "USD/RUB") — ML predict на последних данных.
        """
        if self.model is None:
            if not self.load():
                return {"confidence": 0.5, "action": "neutral", "method": "no_model"}

        # Последние 50 дней
        df = self._load_prices("USD/RUB", limit=100)
        feats = self._make_features(df)
        if feats.empty:
            return {"confidence": 0.5, "action": "neutral", "method": "no_data"}

        X_last = feats[self.feature_names].iloc[-1:].values.astype(np.float32)
        pred_class = int(self.model.predict(X_last)[0])
        proba = self.model.predict_proba(X_last)[0]
        pred_label = self.label_names[pred_class]
        confidence = float(proba[pred_class])

        # Согласованность с текстом: если гипотеза упоминает "растёт" / "падает"
        text_lower = statement.lower()
        action_text = None
        if any(w in text_lower for w in ["растёт", "растет", "рост", "увеличен", "повышен"]):
            action_text = "up"
        elif any(w in text_lower for w in ["падает", "снижен", "уменьшен", "падение"]):
            action_text = "down"

        # Комбинация: ML + текст
        ml_action = {"UP": "up", "DOWN": "down", "FLAT": "flat"}[pred_label]
        consistency = 0.5
        if action_text:
            consistency = 1.0 if action_text == ml_action else 0.3
        else:
            consistency = 0.5

        return {
            "confidence": round(consistency, 4),
            "ml_confidence": round(confidence, 4),
            "ml_prediction": pred_label,
            "text_action": action_text,
            "method": "xgboost",
        }


if __name__ == "__main__":
    wm = WorldModelML()
    print("=== train ===")
    r = wm.train("USD/RUB")
    print(r)
    if r.get("success"):
        print("\n=== predict ===")
        print(wm.predict("Курс USD/RUB растёт из-за инфляции"))
        print(wm.predict("Курс USD/RUB падает из-за укрепления рубля"))
'''

out = Path(r"G:\Romul\scripts\world_model_ml.py")
out.write_text(CONTENT, encoding="utf-8")
print(f"written: {out} ({out.stat().st_size} bytes)")