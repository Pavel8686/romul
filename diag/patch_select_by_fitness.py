"""Патч evolution_engine.py: select() ставит статус по фитнесу, не по рангу."""
from pathlib import Path
src = Path(r"G:\Romul\scripts\evolution_engine.py")
txt = src.read_text(encoding="utf-8")

OLD = """    scored.sort(key=lambda x: x.fitness, reverse=True)
    for h in scored[:top_n]:
        _thr = 0.7 if h.category == "coding" else 0.5
        h.status = "verified" if h.fitness >= _thr else "failed"
    for h in scored[top_n:]:
        h.status = "failed"
    return scored[:top_n]"""

NEW = """    scored.sort(key=lambda x: x.fitness, reverse=True)
    for h in scored:
        _thr = 0.7 if h.category == "coding" else 0.5
        h.status = "verified" if h.fitness >= _thr else "failed"
    return scored[:top_n]"""

if OLD in txt:
    txt = txt.replace(OLD, NEW, 1)
    src.write_text(txt, encoding="utf-8")
    print("FIX applied: select() -> статус по фитнесу для всех, не по рангу")
    print("written:", src, src.stat().st_size, "bytes")
else:
    print("FIX SKIPPED: блок не найден (файл изменён?)")
