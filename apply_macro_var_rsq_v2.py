from pathlib import Path

P = Path("scripts/macro_var.py")
src = P.read_text(encoding="utf-8")

OLD_LINE = "        for col, r2 in zip(self.variables, r.rsquared):\n            lines.append(f\"  {col:12s}  R²={r2:.3f}\")\n"

NEW_LINE = (
    "        for col in self.variables:\n"
    "            resid = r.resid[col]\n"
    "            y = self._endog[col].iloc[-len(resid):]\n"
    "            ss_res = float((resid ** 2).sum())\n"
    "            ss_tot = float(((y - y.mean()) ** 2).sum())\n"
    "            r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0\n"
    "            lines.append(f\"  {col:12s}  R²={r2:.3f}\")\n"
)

# Пробуем и с \r\n, и с \n
variants = [
    OLD_LINE,
    OLD_LINE.replace("\n", "\r\n"),
]

found = False
for v in variants:
    if v in src:
        src = src.replace(v, NEW_LINE, 1)
        found = True
        break

if not found:
    print("❌ Строка 'for col, r2 in zip(self.variables, r.rsquared)' не найдена.")
    print("Открой файл и посмотри строку 77 глазами.")
    raise SystemExit(1)

P.write_text(src, encoding="utf-8")
print("✅ Патч применён")