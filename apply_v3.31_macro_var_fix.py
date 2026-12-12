from pathlib import Path

P = Path("scripts/macro_var.py")
src = P.read_text(encoding="utf-8")

OLD = '''        lines.append("")
        lines.append("R² по уравнениям:")
        for col, r2 in zip(self.variables, r.rsquared):
            lines.append(f"  {col:12s}  R²={r2:.3f}")
'''

NEW = '''        lines.append("")
        lines.append("R² по уравнениям:")
        for col in self.variables:
            y = r.fittedvalues[col] + r.resid[col]   # восстановленное y
            r2 = 1 - (r.resid[col] ** 2).sum() / ((y - y.mean()) ** 2).sum()
            lines.append(f"  {col:12s}  R²={r2:.3f}")
'''

if OLD not in src:
    print("NOT FOUND")
    raise SystemExit(1)

P.write_text(src.replace(OLD, NEW, 1), encoding="utf-8")
print("PATCH APPLIED")