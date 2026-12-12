"""
V3.31.3: настоящий VAR (statsmodels) поверх data/prices/macro.csv.

Отдельный модуль, чтобы не ломать существующий macro_model.py (v3.3, LinearRegression).
"""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
from statsmodels.tsa.api import VAR
from statsmodels.tsa.stattools import grangercausalitytests

log = logging.getLogger(__name__)

DEFAULT_CSV = Path("data/prices/macro.csv")
DEFAULT_VARS = ("rate", "inflation", "gdp", "usd_rub")


class MacroVAR:
    def __init__(self, csv_path: Path | str | None = None,
                 variables: tuple[str, ...] = DEFAULT_VARS,
                 lags: int = 4):
        self.csv_path = Path(csv_path) if csv_path else DEFAULT_CSV
        self.variables = variables
        self.lags = lags
        self._endog: pd.DataFrame | None = None
        self._res = None

    def load(self) -> "MacroVAR":
        if not self.csv_path.exists():
            raise FileNotFoundError(f"{self.csv_path} не найден")
        df = pd.read_csv(self.csv_path, parse_dates=["date"]).sort_values("date")
        cols = [c for c in self.variables if c in df.columns]
        if not cols:
            raise ValueError(f"В {self.csv_path} нет ни одной колонки из {self.variables}")
        self.variables = tuple(cols)

        endog = df.set_index("date")[list(self.variables)].dropna()
        # Убираем константные колонки — VAR на них вырождается
        keep = [c for c in endog.columns if endog[c].nunique() > 1]
        dropped = [c for c in endog.columns if c not in keep]
        if dropped:
            log.info("Отбрасываю константные колонки: %s", dropped)
        self._endog = endog[keep]
        self.variables = tuple(keep)
        return self

    def _fit(self):
        if self._res is not None:
            return
        if self._endog is None or self._endog.empty:
            self.load()
        if len(self._endog) < self.lags + 5:
            raise ValueError(
                f"Слишком мало наблюдений: {len(self._endog)} при lags={self.lags}"
            )
        model = VAR(self._endog)
        self._res = model.fit(self.lags)
        log.info("VAR fitted: vars=%s, lags=%d, obs=%d",
                 self.variables, self.lags, len(self._endog))

    # ---- отчёты ---------------------------------------------------------

    def var_report(self) -> str:
        self._fit()
        r = self._res
        lines = [
            f"VAR (statsmodels): {len(self.variables)} переменных, лаги={self.lags}",
            f"Переменные: {', '.join(self.variables)}",
            f"Наблюдений: {len(self._endog)}",
            f"AIC={r.aic:.2f}  BIC={r.bic:.2f}  HQIC={r.hqic:.2f}",
            "",
            "R² по уравнениям:",
        ]
        for col in self.variables:
            resid = r.resid[col]
            y = self._endog[col].iloc[-len(resid):]
            ss_res = float((resid ** 2).sum())
            ss_tot = float(((y - y.mean()) ** 2).sum())
            r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
            lines.append(f"  {col:12s}  R²={r2:.3f}")

        lines.append("")
        lines.append("Granger (первая переменная ⇒ остальные, p_min по лагам 1..k):")
        primary = self.variables[0]
        for col in self.variables[1:]:
            try:
                sub = self._endog[[col, primary]]
                gr = grangercausalitytests(sub, maxlag=self.lags)
                pvals = [gr[l][0]["ssr_ftest"][1] for l in range(1, self.lags + 1)]
                lines.append(f"  {primary} → {col}: p_min={min(pvals):.3f}")
            except Exception as e:
                lines.append(f"  {primary} → {col}: недоступно ({e})")
        return "\n".join(lines)

    def forecast(self, variable: str, horizon: int = 6) -> pd.DataFrame:
        self._fit()
        if variable not in self.variables:
            raise ValueError(f"{variable!r} не в модели {self.variables}")
        last = self._endog.values[-self.lags:]
        fc = self._res.forecast(last, steps=horizon)
        return pd.DataFrame(fc, columns=list(self.variables))

    def scenario(self, variable: str, shock: float, horizon: int = 6) -> pd.DataFrame:
        """Шок: к последнему значению variable прибавить shock, прогнать VAR."""
        self._fit()
        if variable not in self.variables:
            raise ValueError(f"{variable!r} не в модели {self.variables}")
        idx = self.variables.index(variable)
        last = self._endog.values[-self.lags:].copy()
        last[-1, idx] += float(shock)
        fc = self._res.forecast(last, steps=horizon)
        return pd.DataFrame(fc, columns=list(self.variables))

    def status(self) -> str:
        if self._endog is None:
            return "MacroVAR: данные не загружены"
        if self._res is None:
            return (f"MacroVAR: данные загружены ({len(self._endog)} obs, "
                    f"vars={len(self.variables)}), модель не обучена (lazy)")
        return (f"MacroVAR OK: {len(self.variables)} vars, lags={self.lags}, "
                f"obs={len(self._endog)}, AIC={self._res.aic:.2f}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    m = MacroVAR().load()
    print(m.status())
    print()
    print(m.var_report())
    print()
    print("--- forecast rate, 6 ---")
    print(m.forecast("rate", 6).round(2))
    print()
    print("--- scenario rate +2, 6 ---")
    print(m.scenario("rate", 2.0, 6).round(2))