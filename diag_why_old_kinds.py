from pathlib import Path
import subprocess

ROOT = Path(r"G:\Romul")
S = ROOT / "scripts"

print("=" * 72)
print("1. Docker-образ (гейт docker_ok)")
print("=" * 72)
r = subprocess.run(["docker", "images", "-q", "romul-sandbox:latest"],
                   capture_output=True, text=True, timeout=20)
img = (r.stdout or "").strip()
print("romul-sandbox:latest image ID:", img or "ОТСУТСТВУЕТ")
print("=> have_docker будет:", bool(img))

print("\n" + "=" * 72)
print("2. evolution_engine.py строки 850-895 (выбор видов + ФИЛЬТР)")
print("=" * 72)
pe = S / "evolution_engine.py"
lines = pe.read_text(encoding="utf-8-sig", errors="replace").split("\n")
for i in range(849, min(895, len(lines))):
    print(f"{i+1:4d}: {lines[i].rstrip()[:112]}")

print("\n" + "=" * 72)
print("3. Текущие SPECS в market_oracle.py")
print("=" * 72)
import sys
sys.path.insert(0, str(ROOT))
import scripts.market_oracle as mom
print("видов в SPECS:", len(mom.MarketOracle().SPECS))
print(list(mom.MarketOracle().SPECS.keys()))

print("\n" + "=" * 72)
print("4. Прямой прогон ОДНОЙ генерации по каждому виду")
print("=" * 72)
mo = mom.MarketOracle()
for k in mo.SPECS.keys():
    try:
        t = mo.generate_task(k, seed=99)
        print("  OK  ", k)
    except Exception as e:
        print("  FAIL", k, "->", type(e).__name__, str(e)[:80])
