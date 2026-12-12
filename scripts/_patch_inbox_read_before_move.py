# G:\Romul\scripts\_patch_inbox_read_before_move.py
"""InboxWatcher._process_file: читать text ДО shutil.move."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "inbox_watcher.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4224read"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Найти блок: shutil.move + _file_text
OLD = '''            if result:
                # 5. Переносим в processed
                dest = self.processed / path.name
                if dest.exists():
                    dest = self.processed / f"{path.stem}_{int(datetime.now().timestamp())}{path.suffix}"
                shutil.move(str(path), str(dest))
                print(f"  ✅ Обработан, перемещён в processed/")

                # V4.22.4: добавить text в result (для _check_requests)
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

NEW = '''            if result:
                # V4.22.4: читать text ДО shutil.move (файл ещё существует)
                _file_text = ""
                try:
                    if path.suffix.lower() in (".txt", ".md"):
                        _file_text = path.read_text(encoding="utf-8", errors="ignore")[:2000]
                    else:
                        _file_text = str(result.get("text", ""))[:2000]
                except Exception:
                    _file_text = ""
                # 5. Переносим в processed
                dest = self.processed / path.name
                if dest.exists():
                    dest = self.processed / f"{path.stem}_{int(datetime.now().timestamp())}{path.suffix}"
                shutil.move(str(path), str(dest))
                print(f"  ✅ Обработан, перемещён в processed/")
                return {
                    "file": path.name,
                    "category": category,
                    "chunks": result.get("chunks", 0),
                    "moved_to": str(dest.name),
                    "text": _file_text,
                }'''

if OLD not in text:
    print("НЕТ СОВПАДЕНИЙ — показать текущий блок:")
    import re
    m = re.search(r"            if result:.*?\"text\": _file_text,\s*\}", text, re.DOTALL)
    if m:
        print(repr(m.group(0)[:1500]))
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: text читается ДО shutil.move")