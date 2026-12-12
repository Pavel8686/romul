"""V4.11: chat.py — singleton VectorStore (один PersistentClient на процесс).

ChromaDB 1.x на Windows падает с access violation, если в одном процессе
создать >1 PersistentClient на одну папку. chat.py создаёт 15+ классов
(RAG, InboxWatcher, KnowledgeMetrics, AdapterTrainer, SelfLearningLoop,
ScientificDiscovery, SelfReflection, SelfImprovementLoop, ...), каждый —
свой VectorStore. Патчим VectorStore.__init__ так, чтобы все экземпляры
делили ОДИН объект (и ОДИН клиент ChromaDB).
"""
from pathlib import Path

PATH = Path("scripts/chat.py")
src = PATH.read_text(encoding="utf-8")
src_lf = src.replace("\r\n", "\n")

MARKER = "class RomulChat"

SINGLETON = '''# V4.11: singleton VectorStore — один PersistentClient на процесс.
# ChromaDB 1.x на Windows падает с access violation при >1 клиенте на одну БД.
# chat.py создаёт 15+ классов (RAG, InboxWatcher, KnowledgeMetrics,
# AdapterTrainer, SelfLearningLoop, ...), каждый — свой VectorStore.
# Патчим VectorStore.__init__ — все экземпляры делят ОДИН объект.
import vector_store as _vs_module
_VSTORE_SINGLETON = None
_ORIG_VSTORE_INIT = _vs_module.VectorStore.__init__

def _vstore_singleton_init(self, root, *args, **kwargs):
    global _VSTORE_SINGLETON
    if _VSTORE_SINGLETON is not None:
        # Возвращаем тот же объект: копируем __dict__ в текущий self.
        self.__dict__ = _VSTORE_SINGLETON.__dict__
        return
    _ORIG_VSTORE_INIT(self, root, *args, **kwargs)
    _VSTORE_SINGLETON = self

_vs_module.VectorStore.__init__ = _vstore_singleton_init
# V4.11-END


'''

if MARKER not in src_lf:
    print(f"FAIL: маркер {MARKER!r} не найден в chat.py")
    print("Ищу варианты...")
    import re
    for m in re.finditer(r"^class \w+.*$", src_lf, re.MULTILINE):
        print(f"  {m.group(0)!r}")
    raise SystemExit(1)

if "_vstore_singleton_init" in src_lf:
    print("SKIP: singleton уже добавлен (V4.11 найден).")
    raise SystemExit(0)

src_lf = src_lf.replace(MARKER, SINGLETON + MARKER, 1)
PATH.write_text(src_lf, encoding="utf-8")
print(f"OK: {PATH} — singleton VectorStore добавлен перед {MARKER!r}")