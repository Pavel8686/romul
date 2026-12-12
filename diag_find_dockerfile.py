from pathlib import Path

ROOT = Path(r"G:\Romul")
print("=== Поиск Dockerfile для sandbox ===")
candidates = []
for p in ROOT.rglob("Dockerfile*"):
    try:
        low = str(p).lower()
        if "sandbox" in low or "romul" in low or p.parent.name in ("sandbox","docker"):
            candidates.append(p)
    except Exception:
        pass
for p in candidates:
    print("  ", p.relative_to(ROOT))

# также ищем скрипты сборки
print("\n=== Скрипты сборки sandbox ===")
for p in ROOT.rglob("*.ps1"):
    if "sandbox" in p.stem.lower() or "build" in p.stem.lower():
        print("  ", p.relative_to(ROOT))
for p in ROOT.rglob("*.sh"):
    if "sandbox" in p.stem.lower() or "build" in p.stem.lower():
        print("  ", p.relative_to(ROOT))

# проверяем, работает ли docker daemon
import subprocess
r = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"],
                   capture_output=True, text=True, timeout=20)
print("\n=== docker daemon ===")
print("server version:", (r.stdout or "").strip() or "НЕДОСТУПЕН")
print("returncode:", r.returncode)
if r.stderr:
    print("stderr:", r.stderr[:200])
