# G:\Romul\scripts\_patch_inbox_requests_file.py
"""_check_requests: сравнивать query с СОДЕРЖИМЫМ нового файла (не коллекцией)."""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "inbox_watcher.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4224file"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

m = re.search(r"(    def _check_requests\([^)]*\):.*?)(\n    def |\Z)", text, re.DOTALL)
if not m:
    print("ERROR: _check_requests не найден")
    sys.exit(1)

NEW = '''    def _check_requests(self, result):
        """V4.22.4: сравнивать query с СОДЕРЖИМЫМ нового файла."""
        try:
            from scripts.request_queue import RequestQueue
            from scripts.embedder import Embedder
            import numpy as np
            rq = RequestQueue()
            pending = rq.list_pending(limit=20)
            if not pending:
                return
            # Текст нового файла
            file_text = ""
            if isinstance(result, dict):
                file_text = (result.get("text") or "") + " " + (result.get("title") or "")
            if not file_text.strip():
                print("  [RequestQueue] skip: пустой текст файла")
                return
            emb = Embedder(model_key="large")
            v_file = np.array(emb.embed(file_text[:2000]))
            for req in pending:
                try:
                    v_q = np.array(emb.embed(req["query"]))
                    sim = float(np.dot(v_file, v_q) / (np.linalg.norm(v_file) * np.linalg.norm(v_q) + 1e-9))
                    if sim > 0.7:
                        rq.resolve(req["id"], note=f"sim={sim:.2f}")
                        print(f"  [RequestQueue] resolved: {req['id']} ({req['query'][:60]}) sim={sim:.2f}")
                    else:
                        print(f"  [RequestQueue] skip: {req['id']} ({req['query'][:60]}) sim={sim:.2f}")
                except Exception:
                    pass
        except Exception as e:
            print(f"  [RequestQueue] check error: {e}")

'''

text = text[:m.start(1)] + NEW + text[m.end(1):]
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: _check_requests — сравнение с файлом")