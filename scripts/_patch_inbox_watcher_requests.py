# G:\Romul\scripts\_patch_inbox_watcher_requests.py
"""InboxWatcher: после ingest — проверить RequestQueue, resolve совпадения."""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "inbox_watcher.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4215r"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

if "request_queue" in text:
    print("SKIP: request_queue уже есть")
    sys.exit(0)

# Найти конец _process_file (return result или return None) и вставить _check_requests
# Проще: найти "def _process_file" ... до "def " (следующий) и вставить перед последним return
m = re.search(r"(    def _process_file\([^)]*\):.*?)(\n    def )", text, re.DOTALL)
if not m:
    print("ERROR: _process_file не найден")
    sys.exit(1)

METHOD_BODY = m.group(1)
# Найти "return result" в _process_file
if "return result" not in METHOD_BODY:
    print("ERROR: 'return result' не найден в _process_file")
    sys.exit(2)

CHECK_CODE = '''
        # V4.21.5: проверить RequestQueue — resolve совпадения
        try:
            from scripts.request_queue import RequestQueue
            from scripts.vector_store import VectorStore
            rq = RequestQueue()
            pending = rq.list_pending(limit=20)
            if pending:
                vs = VectorStore()
                for req in pending:
                    try:
                        hits = vs.search(req["query"], n_results=1,
                                         collection=f"knowledge_{req['category']}")
                        if hits and len(hits) > 0:
                            rq.resolve(req["id"], note=f"Найдено в {result.get('title', 'ingest')}")
                            print(f"  [RequestQueue] resolved: {req['id']} ({req['query'][:60]})")
                    except Exception:
                        pass
        except Exception as e:
            print(f"  [RequestQueue] check error: {e}")
        return result
'''

# Заменить "return result" (последнее вхождение в _process_file) на CHECK_CODE
# Найдём позицию "return result" в METHOD_BODY
rel = METHOD_BODY.rfind("        return result")
if rel == -1:
    print("ERROR: 'return result' не найден")
    sys.exit(3)
new_body = METHOD_BODY[:rel] + CHECK_CODE

text = text[:m.start(1)] + new_body + text[m.end(1):]
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: InboxWatcher → RequestQueue (resolve после ingest)")