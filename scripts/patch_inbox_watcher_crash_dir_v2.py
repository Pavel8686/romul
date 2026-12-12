"""V4.12: inbox_watcher.py — вернуть crash_dir (потерян в V4.10 MD5-патче)."""
from pathlib import Path

PATH = Path("scripts/inbox_watcher.py")
src = PATH.read_text(encoding="utf-8")
src_lf = src.replace("\r\n", "\n")

# Маркер: конец __init__ (после self.state = self._load_state())
OLD = """        self.reader = KnowledgeReader(self.root)
        self.sorter = AutoSorter(self.root)
        self.pipeline = AutoLearningPipeline(self.root)

        self.state = self._load_state()
"""

NEW = """        self.reader = KnowledgeReader(self.root)
        self.sorter = AutoSorter(self.root)
        self.pipeline = AutoLearningPipeline(self.root)

        # V4.12: crash_dir (потерян после V4.10 MD5-патча)
        self.crash_dir = self.inbox / "crash"
        self.crash_dir.mkdir(parents=True, exist_ok=True)

        self.state = self._load_state()
"""

if "self.crash_dir" in src_lf:
    print("SKIP: crash_dir уже есть в inbox_watcher.py")
    raise SystemExit(0)

if OLD not in src_lf:
    print("FAIL: не нашёл конец __init__ (reader/sorter/pipeline/state)")
    print("Ищу варианты...")
    import re
    for m in re.finditer(r"self\.state\s*=\s*self\._load_state\(\)", src_lf):
        print(f"  найдено: {m.group(0)!r} на позиции {m.start()}")
    raise SystemExit(1)

src_lf = src_lf.replace(OLD, NEW, 1)
PATH.write_text(src_lf, encoding="utf-8")
print(f"OK: {PATH} — crash_dir добавлен в __init__")