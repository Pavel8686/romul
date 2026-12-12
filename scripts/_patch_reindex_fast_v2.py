from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\reindex_e5base.py")
text = TARGET.read_text(encoding="utf-8-sig")

changed = 0

# 1. batch_size=32 -> 128
if "batch_size=32" in text:
    text = text.replace("batch_size=32", "batch_size=128")
    changed += 1
    print("OK: batch_size=128")

# 2. RESUME_SKIP — после dst = chromadb.PersistentClient
if "RESUME_SKIP" not in text:
    anchor = 'dst = chromadb.PersistentClient(path=str(DST_PATH))'
    if anchor not in text:
        print("[FAIL] не нашёл dst = PersistentClient")
        raise SystemExit(1)
    resume = anchor + '''

# === RESUME_SKIP ===
existing_counts = {}
for _col in dst.list_collections():
    existing_counts[_col.name] = _col.count()
    print(f"[RESUME] {_col.name}: {_col.count()}")

existing_ids = set()
for _col_name, _cnt in existing_counts.items():
    if _cnt == 0:
        continue
    _col = dst.get_collection(_col_name)
    _off = 0
    while _off < _cnt:
        _b = _col.get(limit=1000, offset=_off, include=[])
        existing_ids.update(_b["ids"])
        _off += 1000
    print(f"[RESUME] {_col_name}: загружено {len(existing_ids)} id")
'''
    text = text.replace(anchor, resume, 1)
    changed += 1
    print("OK: RESUME_SKIP добавлен")

# 3. Skip existing_ids в цикле
OLD_ADD = '''        b = batches[col_name]
        b["ids"].append(rec["id"])
        b["docs"].append(rec["document"])
        b["metas"].append(rec["metadata"])'''
NEW_ADD = '''        if rec["id"] in existing_ids:
            continue

        b = batches[col_name]
        b["ids"].append(rec["id"])
        b["docs"].append(rec["document"])
        b["metas"].append(rec["metadata"])'''
if OLD_ADD in text:
    text = text.replace(OLD_ADD, NEW_ADD, 1)
    changed += 1
    print("OK: skip existing_ids в цикле")

# 4. Не удалять непустые коллекции
OLD_NEW = '''        if col_name not in collections:
            try:
                dst.delete_collection(col_name)
            except Exception:
                pass
            collections[col_name] = dst.create_collection(
                col_name, metadata={"hnsw:space": "cosine"}
            )
            batches[col_name] = {"ids": [], "docs": [], "metas": []}
            print(f"NEW collection: {col_name}")'''
NEW_NEW = '''        if col_name not in collections:
            already = existing_counts.get(col_name, 0)
            if already > 0:
                print(f"RESUME {col_name}: пропуск delete ({already} есть)")
                collections[col_name] = dst.get_collection(col_name)
            else:
                collections[col_name] = dst.create_collection(
                    col_name, metadata={"hnsw:space": "cosine"}
                )
                print(f"NEW collection: {col_name}")
            batches[col_name] = {"ids": [], "docs": [], "metas": []}'''
if OLD_NEW in text:
    text = text.replace(OLD_NEW, NEW_NEW, 1)
    changed += 1
    print("OK: не удалять непустые коллекции")

if changed == 0:
    print("SKIP: уже патчен")
    raise SystemExit(0)

TARGET.write_text(text, encoding="utf-8")
import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")
    lines = text.splitlines()
    if 0 < e.lineno <= len(lines):
        print(f"  {lines[e.lineno-1]!r}")