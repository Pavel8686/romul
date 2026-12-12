from pathlib import Path

P = Path("scripts/macro_var.py")
src = P.read_text(encoding="utf-8")

START = "    def var_report(self) -> str:\n"

i0 = src.find(START)
if i0 < 0:
    print("NOT FOUND var_report")
    raise SystemExit(1)

i1 = src.find("    def forecast(self, variable: str, horizon: int = 6)", i0)
if i1 < 0:
    print("NOT FOUND def forecast")
    raise SystemExit(1)

NEW_BODY = (
    "    def var_report(self) -> str:\n"
    "        self._fit()\n"
    "        r = self._res\n"
    "        lines = [\n"
    "            f\"VAR (statsmodels): {len(self.variables)} переменных, лаги={self.lags}\",\n"
    "            f\"Переменные: {', '.join(self.variables)}\",\n"
    "            f\"Наблюдений: {len(self._endog)}\",\n"
    "            f\"AIC={r.aic:.2f}  BIC={r.bic:.2f}  HQIC={r.hqic:.2f}\",\n"
    "            \"\",\n"
    "            \"R\u00b2 по уравнениям:\",\n"
    "        ]\n"
    "        for col in self.variables:\n"
    "            resid = r.resid[col]\n"
    "            y = self._endog[col].iloc[-len(resid):]\n"
    "            ss_res = float((resid ** 2).sum())\n"
    "            ss_tot = float(((y - y.mean()) ** 2).sum())\n"
    "            r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0\n"
    "            lines.append(f\"  {col:12s}  R\u00b2={r2:.3f}\")\n"
    "\n"
    "        lines.append(\"\")\n"
    "        lines.append(\"Granger (первая переменная \u21d2 остальные, p_min по лагам 1..k):\")\n"
    "        primary = self.variables[0]\n"
    "        for col in self.variables[1:]:\n"
    "            try:\n"
    "                sub = self._endog[[col, primary]]\n"
    "                gr = grangercausalitytests(sub, maxlag=self.lags, verbose=False)\n"
    "                pvals = [gr[l][0][\"ssr_ftest\"][1] for l in range(1, self.lags + 1)]\n"
    "                lines.append(f\"  {primary} \u2192 {col}: p_min={min(pvals):.3f}\")\n"
    "            except Exception as e:\n"
    "                lines.append(f\"  {primary} \u2192 {col}: недоступно ({e})\")\n"
    "        return \"\\n\".join(lines)\n"
    "\n"
)

new_src = src[:i0] + NEW_BODY + src[i1:]
P.write_text(new_src, encoding="utf-8")
print("PATCH APPLIED")
