from pathlib import Path
import re, shutil, subprocess

S = Path(r"G:\Romul\scripts")
p = S / "market_oracle.py"
lines = p.read_text(encoding="utf-8-sig", errors="replace").split("\n")
print("=" * 68)
print("MarketOracle: строки 21-92 (класс целиком)")
for i in range(20, min(92, len(lines))):
    print("%4d: %s" % (i + 1, lines[i]))

print("\n" + "=" * 68)
print("DOCKER (без него market-ветка не запустится)")
exe = shutil.which("docker")
print("docker in PATH:", exe)
if exe:
    try:
        r = subprocess.run([exe, "info", "--format", "{{.ServerVersion}}"],
                           capture_output=True, text=True, timeout=25)
        print("server version:", (r.stdout or "").strip()[:60])
        print("stderr:", (r.stderr or "").strip()[:200])
        print("returncode:", r.returncode)
    except Exception as e:
        print("docker info FAIL:", type(e).__name__, str(e)[:120])

print("\n" + "=" * 68)
print("evolution_engine: как выбираются kinds для market")
pe = S / "evolution_engine.py"
if pe.exists():
    txt = pe.read_text(encoding="utf-8-sig", errors="replace").split("\n")
    for i, l in enumerate(txt, 1):
        low = l.lower()
        if any(k in low for k in ("marketoracle", "kind", "have_docker", "docker", "generate_task", "make_test_code")):
            print("%4d: %s" % (i, l.strip()[:115]))
