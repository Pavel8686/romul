from pathlib import Path
P = Path("scripts/macro_var.py")
src = P.read_text(encoding="utf-8")
OLD = 'grangercausalitytests(sub, maxlag=self.lags, verbose=False)'
NEW = 'grangercausalitytests(sub, maxlag=self.lags)'
if OLD not in src:
    print("NOT FOUND")
    raise SystemExit(1)
P.write_text(src.replace(OLD, NEW, 1), encoding="utf-8")
print("PATCH APPLIED")
