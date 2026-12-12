import _tee
import sys
import json
from pathlib import Path
from collections import Counter

ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
DATA = ROOT / "data"

print("=" * 70)
print("D13 FAILURE CLASSIFICATION")
print("=" * 70)


def classify(reason, text=""):
    r = (reason or "").lower()
    if not r.strip():
        return "EMPTY_REASON"
    if "llm" in r or "500" in r or "timeout" in r or "connection" in r:
        return "INFRA_LLM"
    if "docker" in r or "sandbox" in r:
        return "INFRA_DOCKER"
    if "нет числа" in r:
        return "NO_NUMBER (empty/infra?)"
    if "тесты не сгенерированы" in r or "нет числового макро" in r:
        return "ORACLE_GAP"
    if "ожидалось" in r:
        return "GENUINE_NUMERIC"
    if "pytest" in r:
        return "GENUINE_PYTEST"
    if "не парсится" in r or "syntax" in r:
        return "GENUINE_SYNTAX"
    return "OTHER"


for cat in ["coding", "finance"]:
    p = DATA / "knowledge_tree" / (cat + ".json")
    if not p.exists():
        print("\n%s: no tree" % cat)
        continue
    t = json.loads(p.read_text(encoding="utf-8-sig"))
    nodes = t.get("nodes", {})
    failed = t.get("failed", [])
    print("\n=== %s: %d failed / %d nodes ===" % (cat, len(failed), len(nodes)))
    cnt = Counter()
    for fid in failed:
        n = nodes.get(fid, {})
        reason = str(n.get("fossil_reason", ""))
        kind = classify(reason, n.get("text", ""))
        cnt[kind] += 1
        print("  %-26s fit=%.3f %s" % (kind, n.get("fitness", 0), fid[:26]))
        print("      text: %s" % str(n.get("text", ""))[:90])
        print("      why : %s" % reason[:150])
    print("  SUMMARY:", dict(cnt))

print("\n=== RequestQueue ===")
try:
    from scripts.request_queue import RequestQueue
    rq = RequestQueue()
    items = rq.items if hasattr(rq, "items") else []
    print("total:", len(items))
    cats = Counter(x.get("category", "?") for x in items)
    print("by category:", dict(cats))
    texts = Counter(str(x.get("query", x.get("text", "")))[:70] for x in items)
    dups = {k: v for k, v in texts.items() if v > 1}
    print("duplicate queries:", len(dups))
    for k, v in list(dups.items())[:5]:
        print("   x%d  %s" % (v, k))
except Exception as e:
    print("ERR", type(e).__name__, e)

print("\n=== Ollama health ===")
try:
    import requests
    r = requests.get("http://localhost:11434/api/tags", timeout=10)
    names = [m["name"] for m in r.json().get("models", [])]
    print("models:", names[:10])
    r2 = requests.get("http://localhost:11434/api/ps", timeout=10)
    for m in r2.json().get("models", []):
        print("loaded: %-28s size=%.1f GB vram=%.1f GB ctx=%s"
              % (m.get("name", "?"),
                 m.get("size", 0) / 2**30,
                 m.get("size_vram", 0) / 2**30,
                 m.get("context_length", "?")))
except Exception as e:
    print("ERR", type(e).__name__, e)

print("\n=== RAM ===")
try:
    import psutil
    vm = psutil.virtual_memory()
    print("total %.1f GB, available %.1f GB, used %.0f%%"
          % (vm.total / 2**30, vm.available / 2**30, vm.percent))
except Exception:
    print("psutil not installed — skip")

print("\nD13 DONE")
