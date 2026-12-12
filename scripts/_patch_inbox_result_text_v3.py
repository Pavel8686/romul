# G:\Romul\scripts\_patch_inbox_result_text_v3.py
"""InboxWatcher._process_file: добавить text в result (из файла)."""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "inbox_watcher.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4224text3"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

OLD = '''                return {
                    "file": path.name,
                    "category": category,
                    "chunks": result.get("chunks", 0),
                    "moved_to": str(dest.name),
                }'''

NEW = '''                # V4.22.4: добавить text в result (для _check_requests)
                _file_text = ""
                try:
                    if path.suffix.lower() in (".txt", ".md"):
                        _file_text = path.read_text(encoding="utf-8", errors="ignore")[:2000]
                    else:
                        _file_text = str(result.get("text", ""))[:2000]
                except Exception:
                    _file_text = ""
                return {
                    "file": path.name,
                    "category": category,
                    "chunks": result.get("chunks", 0),
                    "moved_to": str(dest.name),
                    "text": _file_text,
                }'''

if OLD not in text:
    print("НЕТ СОВПАДЕНИЙ — return блок не найден")
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: _process_file → text в result")