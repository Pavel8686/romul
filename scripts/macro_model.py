"""
macro_model.py
v3.3 — MacroModel. Контейнер finance. Версия Romul v3.3.

Макроэкономическая модель: VAR + LSTM.
"""

import sys
import json
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).resolve().parent))


class MacroModel:
    """Макроэкономическая модель Romul."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.data_path = self.root / "data" / "macro" / "macro_data.csv"
        self.data_path.parent.mkdir(parents=True, exist_ok=True)
        self.var_model = None
        self.data = None
        # V3.23.2: события для explain_change
        from events_db import EventsDB
        self.events = EventsDB(self.root)

    # =========================================================
    # Синтетические данные (для теста)
    # =========================================================

    def load_real_data(self):
        """Загружает реальные данные + синтетика для отсутствующих."""
        from real_macro_loader import RealMacroLoader
        import pandas as pd
        import numpy as np

        loader = RealMacroLoader(self.root)

        stats = loader.stats()
        if stats["total"] < 10:
            print("  Загрузка реальных данных...")
            loader.load_all(d1="01/01/2023", d2=None)

        rows = loader.get_data()
        if not rows:
            print("  Нет данных")
            return None

        # Конвертируем в DataFrame
        df = pd.DataFrame(rows, columns=["date", "rate", "inflation", "usd_rub", "oil"])
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date")

        # Заполняем пропуски
        df = df.ffill().bfill()

        # Добавляем синтетику для отсутствующих колонок
        np.random.seed(42)
        n = len(df)

        if "gdp" not in df.columns or df["gdp"].isna().all():
            df["gdp"] = 100 + np.cumsum(np.random.randn(n) * 0.5)
            print(f"  gdp: синтетика ({n} записей)")

        if "unemployment" not in df.columns or df["unemployment"].isna().all():
            df["unemployment"] = 5 + np.random.randn(n) * 0.3
            print(f"  unemployment: синтетика ({n} записей)")

        if "oil" not in df.columns or df["oil"].isna().all():
            df["oil"] = 80 + np.cumsum(np.random.randn(n) * 2)
            print(f"  oil: синтетика ({n} записей)")

        # Сохраняем
        df.to_csv(self.data_path)
        print(f"  Загружено: {len(df)} записей")
        print(f"  Период: {df.index[0].date()} — {df.index[-1].date()}")

        self.data = df.reset_index()
        return self.data

    # =========================================================
    # Загрузка
    # =========================================================

    def load_data(self):
        """Загружает данные."""
        if not self.data_path.exists():
            print("  Данных нет. Генерирую синтетику.")
            return self.generate_synthetic_data()

        self.data = pd.read_csv(self.data_path, parse_dates=["date"])
        print(f"  Загружено: {len(self.data)} записей")
        return self.data

    # =========================================================
    # VAR-модель (упрощённая)
    # =========================================================

    def fit_var(self, columns=None, lag=1):
        """Простая VAR-модель (через линейную регрессию)."""
        if self.data is None:
            self.load_data()

        if columns is None:
            columns = ["gdp", "inflation", "rate", "unemployment", "oil", "usd_rub"]

        df = self.data[columns].copy()

        # Создаём лаги
        for col in columns:
            df[f"{col}_lag{lag}"] = df[col].shift(lag)

        df = df.dropna()

        # Обучаем линейную регрессию для каждой переменной
        from sklearn.linear_model import LinearRegression

        models = {}
        lag_cols = [f"{col}_lag{lag}" for col in columns]

        for target in columns:
            X = df[lag_cols].values
            y = df[target].values
            model = LinearRegression()
            model.fit(X, y)
            models[target] = {
                "model": model,
                "score": model.score(X, y),
            }

        self.var_model = {
            "models": models,
            "columns": columns,
            "lag": lag,
        }

        print(f"\nVAR-модель обучена:")
        for target, m in models.items():
            print(f"  {target}: R² = {m['score']:.3f}")

        return self.var_model

    # =========================================================
    # Прогноз
    # =========================================================

    def forecast(self, steps=3):
        """Прогноз на N шагов вперёд."""
        if self.var_model is None:
            self.fit_var()

        columns = self.var_model["columns"]
        lag = self.var_model["lag"]
        models = self.var_model["models"]

        # Последние значения
        last_values = self.data[columns].iloc[-lag:].values

        forecasts = []
        current = last_values[-1].copy()

        for step in range(steps):
            next_values = {}
            for i, col in enumerate(columns):
                model = models[col]["model"]
                pred = model.predict([current])[0]
                next_values[col] = pred

            forecasts.append(next_values)

            # Обновляем current для следующего шага
            current = np.array([next_values[col] for col in columns])

        return forecasts

    # =========================================================
    # Интерпретация
    # =========================================================

    def interpret(self, forecasts):
        """Интерпретирует прогноз."""
        if not forecasts:
            return "Нет прогноза"

        last = self.data.iloc[-1]
        next_step = forecasts[0]

        lines = ["**Макро-прогноз:**", ""]

        # Инфляция
        inf_now = last["inflation"]
        inf_next = next_step["inflation"]
        inf_change = inf_next - inf_now
        lines.append(f"- Инфляция: {inf_now:.1f}% → {inf_next:.1f}% "
                     f"({'рост' if inf_change > 0 else 'снижение'})")

        # Ставка
        rate_now = last["rate"]
        rate_next = next_step["rate"]
        lines.append(f"- Ключевая ставка: {rate_now:.1f}% → {rate_next:.1f}%")

        # ВВП
        gdp_now = last["gdp"]
        gdp_next = next_step["gdp"]
        gdp_change = (gdp_next - gdp_now) / gdp_now * 100
        lines.append(f"- ВВП: {gdp_now:.1f} → {gdp_next:.1f} ({gdp_change:+.2f}%)")

        # Курс
        usd_now = last["usd_rub"]
        usd_next = next_step["usd_rub"]
        lines.append(f"- USD/RUB: {usd_now:.2f} → {usd_next:.2f}")

        # Нефть
        oil_now = last["oil"]
        oil_next = next_step["oil"]
        lines.append(f"- Нефть: ${oil_now:.1f} → ${oil_next:.1f}")

        # Выводы
        lines.append("")
        lines.append("**Выводы:**")
        if inf_change > 0.1:
            lines.append("- Инфляция растёт → ЦБ может повысить ставку")
        elif inf_change < -0.1:
            lines.append("- Инфляция снижается → ЦБ может понизить ставку")
        else:
            lines.append("- Инфляция стабильна")

        if gdp_change > 0.05:
            lines.append("- Экономика растёт")
        elif gdp_change < -0.05:
            lines.append("- Экономика замедляется")
        else:
            lines.append("- Экономика стабильна")

        # Сравниваем прогноз с прогнозом
        if len(forecasts) >= 2:
            rate_1 = forecasts[0]["rate"]
            rate_last = forecasts[-1]["rate"]
            if rate_last > rate_1 + 0.05:
                lines.append("- Ставка растёт в прогнозе → давление на рубль")
            elif rate_last < rate_1 - 0.05:
                lines.append("- Ставка снижается в прогнозе → поддержка рубля")

        return "\n".join(lines)

    # =========================================================
    # Статистика
    # =========================================================

    def stats(self):
        """Статистика модели."""
        if self.data is None:
            self.load_data()

        return {
            "records": len(self.data),
            "columns": list(self.data.columns),
            "period": f"{self.data['date'].iloc[0].date()} — {self.data['date'].iloc[-1].date()}",
            "last_values": {
                col: round(float(self.data[col].iloc[-1]), 2)
                for col in self.data.columns if col != "date"
            },
        }


    # =========================================================
    # V3.23.2: каузальный отчёт
    # =========================================================

    def explain_change(self, field, date_from, date_to):
        """V3.23.2: объяснить изменение поля через события.

        field: 'usd_rub', 'rate', 'inflation', 'gdp', 'oil'
        date_from, date_to: 'YYYY-MM-DD'
        """
        events = self.events.get_events(date_from, date_to)
        if not events:
            return f"Нет событий в диапазоне {date_from}..{date_to}."

        lines = [f"Изменение {field} за {date_from}..{date_to}:"]
        for e in events:
            sign = "🟢" if e["impact"] > 0 else ("🔴" if e["impact"] < 0 else "⚪")
            before = e.get("before_state") or {}
            after = e.get("after_state") or {}
            changes = []
            for k in after:
                if k in before and before[k] != after[k]:
                    changes.append(f"{k}: {before[k]} → {after[k]}")
            changes_str = f" ({', '.join(changes)})" if changes else ""
            lines.append(
                f"  {e['date']} [{e['event_type']}] {e['description']}"
                f"{changes_str} {sign}{e['impact']:+.2f}"
            )
        total = sum(e["impact"] for e in events)
        lines.append(f"\nСуммарный impact: {total:+.2f} ({len(events)} событий)")
        return "\n".join(lines)
if __name__ == "__main__":
    print("=" * 60)
    print("Тест MacroModel")
    print("=" * 60)

    model = MacroModel()

    # 1. Данные
    print("\n--- 1. Загрузка реальных данных ---")
    model.load_real_data()

    # 2. VAR
    print("\n--- 2. Обучение VAR (lag=3) ---")
    model.fit_var(lag=3)

    # 3. Прогноз
    print("\n--- 3. Прогноз на 3 месяца ---")
    forecasts = model.forecast(steps=3)
    for i, f in enumerate(forecasts, 1):
        print(f"\n  Месяц +{i}:")
        for col, val in f.items():
            print(f"    {col}: {val:.2f}")

    # 4. Интерпретация
    print("\n--- 4. Интерпретация ---")
    interpretation = model.interpret(forecasts)
    print(interpretation)

    # 5. Статистика
    print("\n--- 5. Статистика ---")
    stats = model.stats()
    print(f"  Записей: {stats['records']}")
    print(f"  Период: {stats['period']}")
    print(f"  Последние значения: {stats['last_values']}")

    print()
    print("=" * 60)
    print("MacroModel работает.")
    print("=" * 60)
