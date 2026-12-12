"""V3.31.3: обёртка для /macro команд в чате."""
from __future__ import annotations

import logging
from pathlib import Path

log = logging.getLogger(__name__)


class MacroForecaster:
    def __init__(self, root=None):
        self.root = Path(root) if root else Path(__file__).resolve().parent.parent
        self._var = None
        self._var_err = None

    def _get_var(self):
        if self._var is not None or self._var_err is not None:
            return self._var
        try:
            from macro_var import MacroVAR
            m = MacroVAR(csv_path=self.root / "data" / "prices" / "macro.csv").load()
            self._var = m
        except Exception as e:
            log.warning("MacroVAR недоступен: %s", e)
            self._var_err = str(e)
        return self._var

    def forecast_report(self, variable="rate", horizon=6):
        m = self._get_var()
        if m is None:
            return self._fallback_forecast(horizon)
        try:
            df = m.forecast(variable, horizon=horizon)
            lines = [f"Прогноз VAR для {variable} на {horizon} шагов:"]
            for i, row in enumerate(df.itertuples(index=False), 1):
                vals = ", ".join(f"{c}={getattr(row, c):.2f}" for c in df.columns)
                lines.append(f"  +{i}: {vals}")
            return "\n".join(lines)
        except Exception as e:
            return f"Ошибка forecast: {e}"

    def var_report(self):
        m = self._get_var()
        if m is None:
            return f"VAR недоступен: {self._var_err}"
        try:
            return m.var_report()
        except Exception as e:
            return f"Ошибка var_report: {e}"

    def scenario_report(self, variable, shock, horizon=6):
        m = self._get_var()
        if m is None:
            return f"Scenario недоступен: {self._var_err}"
        try:
            df = m.scenario(variable, shock, horizon=horizon)
            lines = [f"Сценарий: {variable} += {shock:+.2f}, горизонт {horizon}"]
            for i, row in enumerate(df.itertuples(index=False), 1):
                vals = ", ".join(f"{c}={getattr(row, c):.2f}" for c in df.columns)
                lines.append(f"  +{i}: {vals}")
            return "\n".join(lines)
        except Exception as e:
            return f"Ошибка scenario: {e}"

    def status_report(self):
        m = self._get_var()
        lines = []
        if m is None:
            lines.append(f"MacroVAR: НЕ загружен ({self._var_err})")
        else:
            lines.append(m.status())
        try:
            from macro_model import MacroModel
            old = MacroModel(self.root)
            st = old.stats()
            lines.append(f"MacroModel (v3.3): {st['records']} записей, {st['period']}")
        except Exception as e:
            lines.append(f"MacroModel (v3.3): недоступен ({e})")
        return "\n".join(lines)

    def _fallback_forecast(self, horizon):
        try:
            from macro_model import MacroModel
            mm = MacroModel(self.root)
            mm.load_data()
            fc = mm.forecast(steps=horizon)
            return mm.interpret(fc)
        except Exception as e:
            return f"И forecast, и fallback недоступны: {e}"


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    f = MacroForecaster()
    print("=== status ===")
    print(f.status_report())
    print("\n=== var ===")
    print(f.var_report())
    print("\n=== forecast rate 6 ===")
    print(f.forecast_report("rate", 6))
    print("\n=== scenario rate +2 ===")
    print(f.scenario_report("rate", 2.0, 6))
