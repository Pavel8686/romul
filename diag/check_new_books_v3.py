import sys
from pathlib import Path
sys.path.insert(0, r"G:\Romul")

try:
    import chromadb
    client = chromadb.PersistentClient(path=r"G:\Romul\data\vector_db")
    
    # Получаем коллекцию БЕЗ указания embedding_function
    coll = client.get_collection("knowledge_finance")
    total = coll.count()
    print(f"📚 Всего чанков в knowledge_finance: {total:,}")
    print("=" * 70)
    
    # Ключевые слова из НОВЫХ книг (которых не должно было быть в старых данных)
    keywords = {
        "Fabozzi": "Frank J. Fabozzi (Bond Markets / Handbook of Fixed Income)",
        "Damodaran": "Aswath Damodaran (Valuation / Corporate Finance)",
        "CAIA": "CAIA 2023 Level II SchweserNotes",
        "Mankiw": "N. Gregory Mankiw (Macroeconomics)",
        "Schweser": "Schweser 2024 Notes (CFA)",
        "PMBOK": "PMBOK Guide (Project Management)",
        "BABOK": "BABOK Guide (Business Analysis)",
        "Burenin": "Буренин А.Н. (Деривативы / Дюрация)",
        "Tuckman": "Bruce Tuckman (Fixed Income Securities)",
        "Hull": "John C. Hull (Risk Management)",
    }
    
    print("🔍 Поиск новых книг по ключевым словам в содержимом чанков:\n")
    found_any = False
    
    for kw, book_name in keywords.items():
        try:
            # Ищем по содержимому документа
            results = coll.get(
                where_document={"$contains": kw},
                limit=5,
                include=["metadatas", "documents"]
            )
            count = len(results["documents"]) if results["documents"] else 0
            
            if count > 0:
                found_any = True
                print(f"✅ {book_name}")
                print(f"   Найдено чанков с '{kw}': {count}")
                # Показываем источники
                sources = set()
                for meta in results["metadatas"]:
                    src = meta.get("source", "unknown")
                    sources.add(src)
                print(f"   Источники: {', '.join(sorted(sources))}")
                # Показываем первый чанк
                if results["documents"]:
                    snippet = results["documents"][0][:150].replace("\n", " ")
                    print(f"   Пример: {snippet}...")
                print()
            else:
                print(f"❌ {book_name}")
                print(f"   '{kw}' НЕ НАЙДЕН в базе\n")
                
        except Exception as e:
            print(f"⚠️ Ошибка поиска '{kw}': {str(e)[:80]}\n")
    
    print("=" * 70)
    if found_any:
        print("✅ НОВЫЕ КНИГИ ПРИСУТСТВУЮТ в базе знаний!")
    else:
        print("❌ НОВЫЕ КНИГИ ОТСУТСТВУЮТ в базе знаний!")
        print("   InboxWatcher их не проиндексировал.")
        
except Exception as e:
    print(f"❌ Критическая ошибка: {e}")
    import traceback
    traceback.print_exc()
