"""
financial_advisor.py
B19 — FinancialAdvisor. Контейнер finance. Версия Romul v2.4.

Собирает все данные и формирует финансовый отчёт с рекомендацией.
"""

import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from market_data import MarketDataLoader
from technical_analysis import TechnicalAnalyzer
from news_analysis import NewsAnalyzer
from forecast import Forecast


class FinancialAdvisor:
    """Финансовый советник Romul."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.loader = MarketDataLoader(self.root)
        self.ta = TechnicalAnalyzer(self.root)
        self.news = NewsAnalyzer(self.root)
        self.forecast = Forecast(self.root)

    # =========================================================
    # Полный анализ
    # =========================================================

    def analyze(self, ticker):
        """Полный финансовый анализ тикера."""
        print(f"\n[Advisor] Анализ {ticker}...")

        # 1. Котировки
        latest = self.loader.get_latest(ticker)
        if not latest:
            return {
                "ticker": ticker,
                "error": "Нет данных по тикеру",
            }

        # 2. Технический анализ
        ta_result = self.ta.analyze(ticker)

        # 3. Новости
        news_summary = self.news.get_sentiment_summary(limit=20)

        # 4. Прогноз
        forecast_result = None
        try:
            # Быстрое обучение на синтетике (для демо)
            self.forecast.generate_synthetic(ticker, n=200)
            train_result = self.forecast.train(ticker)
            if train_result:
                forecast_result = self.forecast.predict(ticker)
        except Exception as e:
            print(f"  Прогноз недоступен: {e}")

        # 5. Рекомендация
        recommendation = self._build_recommendation(
            latest, ta_result, news_summary, forecast_result
        )

        return {
            "ticker": ticker,
            "price": latest["price"],
            "source": latest["source"],
            "timestamp": datetime.now().isoformat(),
            "technical": ta_result,
            "news": news_summary,
            "forecast": forecast_result,
            "recommendation": recommendation,
        }

    # =========================================================
    # Рекомендация
    # =========================================================

    def _build_recommendation(self, latest, ta, news, forecast):
        """Формирует рекомендацию на основе всех данных."""
        rec = {
            "action": "HOLD",
            "confidence": 0.0,
            "risk": "medium",
            "signals": [],
            "notes": [],
        }

        if "error" in ta:
            rec["notes"].append("Технический анализ недоступен")
            return rec

        signals = ta.get("signals", [])
        trend = ta.get("trend", "unknown")
        rsi = ta["indicators"].get("rsi14")

        # Анализ тренда
        if trend == "up":
            rec["signals"].append("trend_up")
        elif trend == "down":
            rec["signals"].append("trend_down")

        # RSI
        if rsi is not None:
            if rsi > 70:
                rec["signals"].append("overbought")
                rec["notes"].append("RSI в зоне перекупленности — возможна коррекция")
            elif rsi < 30:
                rec["signals"].append("oversold")
                rec["notes"].append("RSI в зоне перепроданности — возможен отскок")

        # Новости
        news_avg = news.get("avg", 0)
        if news_avg < -0.2:
            rec["signals"].append("negative_news")
            rec["notes"].append("Негативный новостной фон")
        elif news_avg > 0.2:
            rec["signals"].append("positive_news")
            rec["notes"].append("Позитивный новостной фон")

        # Прогноз
        if forecast:
            pred = forecast.get("prediction")
            proba = forecast.get("probabilities", {})
            if pred == "UP" and proba.get("UP", 0) > 0.5:
                rec["signals"].append("forecast_up")
                rec["notes"].append(f"Прогноз UP (уверенность {proba['UP']:.2f})")
            elif pred == "DOWN" and proba.get("DOWN", 0) > 0.5:
                rec["signals"].append("forecast_down")
                rec["notes"].append(f"Прогноз DOWN (уверенность {proba['DOWN']:.2f})")

        # Итоговая рекомендация
        buy_signals = sum(1 for s in rec["signals"] if s in ("trend_up", "forecast_up", "positive_news"))
        sell_signals = sum(1 for s in rec["signals"] if s in ("trend_down", "forecast_down", "negative_news", "overbought"))

        if buy_signals > sell_signals:
            rec["action"] = "BUY"
            rec["confidence"] = round(buy_signals / 4, 2)
        elif sell_signals > buy_signals:
            rec["action"] = "SELL"
            rec["confidence"] = round(sell_signals / 4, 2)
        else:
            rec["action"] = "HOLD"
            rec["confidence"] = 0.5

        # Риск
        if rsi is not None and (rsi > 70 or rsi < 30):
            rec["risk"] = "high"
        elif news_avg < -0.3:
            rec["risk"] = "high"
        else:
            rec["risk"] = "medium"

        return rec

    # =========================================================
    # Форматирование отчёта
    # =========================================================

    def format_report(self, result):
        """Красиво печатает отчёт."""
        print()
        print("=" * 60)
        print(f"ФИНАНСОВЫЙ АНАЛИЗ: {result['ticker']}")
        print("=" * 60)

        if "error" in result:
            print(f"  Ошибка: {result['error']}")
            print("=" * 60)
            return

        print(f"  Цена:      {result['price']}")
        print(f"  Источник:  {result['source']}")
        print()

        # Технический анализ
        ta = result.get("technical", {})
        if "error" not in ta:
            print("  📊 Технический анализ:")
            print(f"    Тренд:    {ta.get('trend')}")
            print(f"    RSI:      {ta['indicators'].get('rsi14')}")
            print(f"    MACD:     {ta['indicators'].get('macd')}")
            print(f"    BB:       [{ta['indicators'].get('bb_lower')}, {ta['indicators'].get('bb_upper')}]")
            print()

        # Новости
        news = result.get("news", {})
        print(f"  📰 Новости (средний sentiment): {news.get('avg', 0)}")
        print(f"    Позитивных: {news.get('positive', 0)}")
        print(f"    Негативных: {news.get('negative', 0)}")
        print()

        # Прогноз
        forecast = result.get("forecast")
        if forecast:
            print(f"  🔮 Прогноз:")
            print(f"    Направление: {forecast.get('prediction')}")
            for label, p in forecast.get("probabilities", {}).items():
                print(f"    {label}: {p}")
            print()

        # Рекомендация
        rec = result.get("recommendation", {})
        print("  💡 РЕКОМЕНДАЦИЯ:")
        print(f"    Действие:    {rec.get('action')}")
        print(f"    Уверенность: {rec.get('confidence')}")
        print(f"    Риск:        {rec.get('risk')}")
        print(f"    Сигналы:     {', '.join(rec.get('signals', []))}")
        print("    Заметки:")
        for note in rec.get("notes", []):
            print(f"      - {note}")
        print()

        print("  ⚠️  DISCLAIMER: Это аналитика, а не финансовая рекомендация.")
        print("      Решения принимайте самостоятельно.")
        print("=" * 60)

    # =========================================================
    # Советы по вкладам
    # =========================================================

    def advice_deposits(self, cb_rate=16.0):
        """Советы по вкладам."""
        print()
        print("=" * 60)
        print("СОВЕТЫ ПО ВКЛАДАМ")
        print("=" * 60)
        print(f"  Ключевая ставка ЦБ РФ: {cb_rate}%")
        print()

        if cb_rate >= 15:
            print("  ✅ Высокая ставка — вклады выгодны.")
            print("  Рекомендация:")
            print("    - Открыть вклад на 6-12 месяцев")
            print("    - Ставка должна быть не ниже 14%")
            print("    - Рассмотреть накопительные счета с процентом на остаток")
        elif cb_rate >= 10:
            print("  ⚠️  Средняя ставка — вклады умеренно выгодны.")
            print("  Рекомендация:")
            print("    - Краткосрочные вклады (3-6 месяцев)")
            print("    - Следить за изменением ставки")
        else:
            print("  ❌ Низкая ставка — вклады невыгодны.")
            print("  Рекомендация:")
            print("    - Рассмотреть другие инструменты")
            print("    - Облигации, фонды")
        print("=" * 60)

    # =========================================================
    # Советы по инвестициям
    # =========================================================

    def advice_investments(self, risk_profile="moderate"):
        """Советы по инвестициям."""
        print()
        print("=" * 60)
        print(f"СОВЕТЫ ПО ИНВЕСТИЦИЯМ (профиль: {risk_profile})")
        print("=" * 60)

        if risk_profile == "conservative":
            print("  🛡️  Консервативный портфель:")
            print("    - Облигации: 70%")
            print("    - Акции: 20%")
            print("    - Золото: 10%")
            print("    - Риск: низкий")
        elif risk_profile == "aggressive":
            print("  🚀 Агрессивный портфель:")
            print("    - Акции: 70%")
            print("    - Облигации: 20%")
            print("    - Крипта: 10%")
            print("    - Риск: высокий")
        else:
            print("  ⚖️  Умеренный портфель:")
            print("    - Акции: 50%")
            print("    - Облигации: 40%")
            print("    - Золото: 10%")
            print("    - Риск: средний")

        print()
        print("  📌 Общие принципы:")
        print("    - Диверсификация (не вкладывать всё в одно)")
        print("    - Долгосрочный горизонт (3+ лет)")
        print("    - Регулярное ребалансирование")
        print("    - Резервный фонд (3-6 месяцев расходов)")
        print()
        print("  ⚠️  DISCLAIMER: Не финансовая рекомендация.")
        print("=" * 60)


if __name__ == "__main__":
    print("=" * 60)
    print("Тест FinancialAdvisor")
    print("=" * 60)

    advisor = FinancialAdvisor()

    # Анализ USD/RUB
    result = advisor.analyze("USD/RUB")
    advisor.format_report(result)

    # Советы
    advisor.advice_deposits(cb_rate=16.0)
    advisor.advice_investments(risk_profile="moderate")

    print()
    print("=" * 60)
    print("FinancialAdvisor работает.")
    print("=" * 60)