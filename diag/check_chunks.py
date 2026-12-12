import sys
from pathlib import Path
sys.path.insert(0, r"G:\Romul")

try:
    from chromadb import PersistentClient
    
    db_path = Path(r"G:\Romul\data\vector_db")
    if not db_path.exists():
        print(f"❌ Vector DB не найдена: {db_path}")
        sys.exit(1)
    
    client = PersistentClient(path=str(db_path))
    
    # Получаем список коллекций (имена как строки)
    all_collections = client.list_collections()
    collection_names = [c.name for c in all_collections]
    
    print("=" * 70)
    print("СТАТИСТИКА ВЕКТОРНОЙ БАЗЫ ROMUL")
    print("=" * 70)
    print(f"Путь: {db_path}")
    print(f"Коллекций: {len(collection_names)}")
    print("-" * 70)
    print(f"{'Коллекция':<30} {'Чанков':>12}")
    print("-" * 70)
    
    total_chunks = 0
    for coll_name in sorted(collection_names):
        try:
            coll = client.get_collection(coll_name)
            count = coll.count()
            total_chunks += count
            print(f"{coll_name:<30} {count:>12,}")
        except Exception as e:
            print(f"{coll_name:<30} {'ERROR':>12} ({str(e)[:40]})")
    
    print("-" * 70)
    print(f"{'ИТОГО':<30} {total_chunks:>12,}")
    print("=" * 70)
    
    # Размер папки vector_db на диске
    total_size = sum(f.stat().st_size for f in db_path.rglob("*") if f.is_file())
    print(f"\nРазмер vector_db на диске: {total_size / (1024**3):.2f} ГБ")
    
except ImportError:
    print("❌ ChromaDB не установлен. Установите: pip install chromadb")
except Exception as e:
    print(f"❌ Ошибка: {e}")
    import traceback
    traceback.print_exc()
