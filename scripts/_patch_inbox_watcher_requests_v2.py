# G:\Romul\scripts\_patch_inbox_watcher_requests_v2.py
"""InboxWatcher._process_file: проверить RequestQueue перед return dict."""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "inbox_watcher.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4215r2"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

if "request_queue" in text:
    print("SKIP: request_queue уже есть")
    sys.exit(0)

# Добавить метод _check_requests ПЕРЕД _process_file
METHOD = '''    def _check_requests(self, result):
        """V4.21.5: проверить RequestQueue после ingest (resolve совпадения)."""
        try:
            from scripts.request_queue import RequestQueue
            from scripts.vector_store import VectorStore
            rq = RequestQueue()
            pending = rq.list_pending(limit=20)
            if not pending:
                return
            vs = VectorStore()
            for req in pending:
                try:
                    hits = vs.search(req["query"], n_results=1,
                                     collection=f"knowledge_{req['category']}")
                    if hits and len(hits) > 0:
                        title = result.get("title", "ingest") if isinstance(result, dict) else "ingest"
                        rq.resolve(req["id"], note=f"Найдено в {title}")
                        print(f"  [RequestQueue] resolved: {req['id']} ({req['query'][:60]})")
                except Exception:
                    pass
        except Exception as e:
            print(f"  [RequestQueue] check error: {e}")

'''

# Найти "    def _process_file" и вставить METHOD перед ним
m = re.search(r"^(    def _process_file)", text, re.MULTILINE)
if not m:
    print("ERROR: _process_file не найден")
    sys.exit(1)

insert_pos = m.start()
text = text[:insert_pos] + METHOD + text[insert_pos:]

# Заменить каждый "return {" ВНУТРИ _process_file на "_check_requests({...}); return ..."
# Найти блок _process_file
m2 = re.search(r"(    def _process_file.*?)(\n    def |\Z)", text, re.DOTALL)
if not m2:
    print("ERROR: _process_file блок не найден")
    sys.exit(2)

block = m2.group(1)

# Найти все "return {" и заменить на "_check_requests(...)\n        return {...}"
# Осторожно: "return {" на 8 отступах (внутри метода)
import re as _re
def replace_return_dict(match):
    indent = match.group(1)
    return f"{indent}_check_requests(result)\n{indent}return {{"

# Найти "        return {" (8 пробелов + return {)
new_block = _re.sub(r"(        )return \{", replace_return_dict, block)

# Но нужно передать result — его нет. Используем только что созданный dict.
# Проще: заменить на "_check_requests(locals().get('result', {}))\n        return {"
# Или — вернуть dict в переменную, потом check, потом return.
# Но _process_file большой — сложно. Проще: после return dict — check не сделать.
# Альтернатива: вынести dict в переменную.
# Сделаем: заменить "        return {" на "        _result = {" и потом добавить "        _check_requests(_result)\n        return _result" после закрывающей "}".

# Это сложно с regex. Проще — НЕ трогать _process_file. Сделать check в scan().

# Откатим вставку METHOD перед _process_file и сделаем в scan().
text = text[:insert_pos] + text[insert_pos + len(METHOD):]

# Найти scan() и вставить check после "for ... _process_file"
m3 = re.search(r"(    def scan\([^)]*\):.*?)(\n    def )", text, re.DOTALL)
if not m3:
    print("ERROR: scan() не найден")
    sys.exit(3)

# Найти "result = self._process_file(...)" в scan
scan_body = m3.group(1)
if "result = self._process_file" not in scan_body:
    print("WARN: 'result = self._process_file' не найден в scan — показать scan:")
    print(repr(scan_body[:1500]))
    sys.exit(4)

# Заменить "result = self._process_file(...)" на "result = self._process_file(...)\n            self._check_requests(result)"
new_scan_body = scan_body.replace(
    "result = self._process_file(",
    "result = self._process_file(",
)
# Проще: вставить check ПОСЛЕ result = self._process_file(...)
# Найти конец строки с result = self._process_file
import re as _re2
mm = _re2.search(r"( +)result = self\._process_file\([^\n]*\)\n", new_scan_body)
if not mm:
    print("ERROR: не найден result = self._process_file(...)")
    sys.exit(5)
indent = mm.group(1)
insert_after = mm.end()
new_scan_body = new_scan_body[:insert_after] + f"{indent}self._check_requests(result)\n" + new_scan_body[insert_after:]

text = text[:m3.start(1)] + new_scan_body + text[m3.end(1):]

# Добавить _check_requests метод перед _process_file
m4 = re.search(r"^(    def _process_file)", text, re.MULTILINE)
if m4:
    text = text[:m4.start()] + METHOD + text[m4.start():]
    print("  + метод _check_requests добавлен")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: InboxWatcher.scan → _check_requests(result)")