import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(r"G:\Romul")))
from scripts.external_sources import full_report

# Используем корректный тикер YDEX вместо YAND
r = full_report(
    shares=["LKOH", "SBER", "GAZP", "YDEX"],
    bonds=["SU26238RMFS2", "SU52005RMFS4"],
    indices=["IMOEX", "RTSI"]
)

p = Path(r"G:\Romul\data\market_full_report.json")
p.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
print("Saved:", p)

print("\n=== Validation ===")
for k, v in r.get("validation", {}).items():
    print(f"{k} -> {v}")

print("\n=== FX (ЦБ РФ) ===")
fx = r.get("fx", {})
if "error" in fx:
    print("FX Error:", fx["error"])
else:
    for code in ("USD", "EUR", "CNY"):
        item = fx.get(code)
        if item:
            print(f"{code}: {item['per_unit']:.4f} руб. за единицу ({item['name']})")
        else:
            print(f"{code}: нет данных")

print("\n=== Shares ===")
for s, snap in r.get("shares", {}).items():
    if "error" in snap:
        print(f"{s} -> ERROR: {snap['error']}")
    elif snap.get("n", 0) == 0:
        print(f"{s} -> Нет данных (проверьте тикер, возможно, торги приостановлены или тикер изменён)")
    else:
        print(f"{s}: price={snap.get('last', 0):.2f}, cagr={snap.get('cagr', 0)*100:.2f}%, "
              f"sigma={snap.get('sigma_annual', 0)*100:.2f}%, mdd={snap.get('max_drawdown', 0)*100:.2f}%")

print("\n=== Bonds ===")
for b, data in r.get("bonds", {}).items():
    if "error" in data:
        print(f"{b} -> ERROR: {data['error']}")
    else:
        print(f"{b} ({data.get('SHORTNAME')}): price={data.get('PREVPRICE')}%, YTM={data.get('YIELD')}%")
