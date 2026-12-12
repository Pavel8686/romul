# G:\Romul\scripts\_patch_inbox_requests_strict.py
"""InboxWatcher._check_requests: resolve только при similarity > 0.7."""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "inbox_watcher.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4224strict"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Найти _check_requests
m = re.search(r"(    def _check_requests\([^)]*\):.*?)(\n    def |\Z)", text, re.DOTALL)
if not m:
    print("ERROR: _check_requests не найден")
    sys.exit(1)

OLD = m.group(1)
print(f"=== _check_requests: {len(OLD)} символов ===")

NEW = '''    def _check_requests(self, result):
        """V4.22.4: проверить RequestQueue (только similarity > 0.7)."""
        try:
            from scripts.request_queue import RequestQueue
            from scripts.vector_store import VectorStore
            rq = RequestQueue()
            pending = rq.list_pending(limit=20)
            if not pending:
                return
            vs = VectorStore()
            title = result.get("title", "") if isinstance(result, dict) else ""
            content = result.get("text", "") if isinstance(result, dict) else ""
            for req in pending:
                try:
                    hits = vs.search(req["query"], n_results=3,
                                     collection=f"knowledge_{req['category']}")
                    if not hits:
                        continue
                    # V4.22.4: similarity = 1 - distance, порог 0.7
                    best = min(hits, key=lambda h: h.get("distance", 1.0))
                    distance = best.get("distance", 1.0)
                    similarity = 1.0 - distance
                    if similarity > 0.7:
                        rq.resolve(req["id"],
                                   note=f"similarity={similarity:.2f} ({title})")
                        print(f"  [RequestQueue] resolved: {req['id']} ({req['query'][:60]}) sim={similarity:.2f}")
                    else:
                        print(f"  [RequestQueue] skip: {req['id']} (sim={similarity:.2f} < 0.7)")
                except Exception:
                    pass
        except Exception as e:
            print(f"  [RequestQueue] check error: {e}")

'''

text = text[:m.start(1)] + NEW + text[m.end(1):]
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: _check_requests — similarity > 0.7")