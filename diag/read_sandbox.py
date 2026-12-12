try:
    import _tee
except Exception:
    pass
import re
from pathlib import Path
ROOT = Path(r"G:\Romul")
DST = ROOT / "deploy_h100" / "scripts"
print("=" * 70)
print("sandbox_docker.py FULL SOURCE")
print("=" * 70)
p = DST / "sandbox_docker.py"
print(p.read_text(encoding="utf-8-sig"))
print("=" * 70)
print("NETWORK / EXTERNAL FILE ACCESS SCAN")
print("=" * 70)
KEY = ["requests", "urllib", "http", "socket", "ollama",
       "G:\\", "G:/", "localhost", "127.0.0.1", "api/",
       "open(", ".json", "models/", "data/"]
for name in ["sandbox_docker.py", "strong_test_generator.py",
             "macro_oracle.py", "replay_buffer.py"]:
    txt = (DST / name).read_text(encoding="utf-8-sig")
    hits = []
    for i, ln in enumerate(txt.splitlines()):
        low = ln.lower()
        for k in KEY:
            if k.lower() in low and not ln.strip().startswith("#"):
                hits.append((i + 1, ln.strip()))
                break
    print("")
    print("--- %s: %d hits ---" % (name, len(hits)))
    for n, ln in hits[:25]:
        print("   %4d: %s" % (n, ln[:95]))
    if len(hits) > 25:
        print("   ... +%d more" % (len(hits) - 25))
print("")
print("DONE")
