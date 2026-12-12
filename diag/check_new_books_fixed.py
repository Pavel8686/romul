import sys
from pathlib import Path
sys.path.insert(0, r"G:\Romul")

try:
    import chromadb
    from chromadb.utils import embedding_functions
    
    # Явно указываем использовать ту же 768-мерную модель, что и при индексации
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=r"G:\Romul\models\e5-base",
        device="cpu"
    )
    
    client = chromadb.PersistentClient(path=r"G:\Romul\data\vector_db")
    coll = client.get_collection("knowledge_finance", embedding_function=ef)
    
    keywords = "Fabozzi CAIA 2023 Damodaran Mankiw"
    print(f"🔍 Поиск по ключевым словам: '{keywords}'...")
    
    results = coll.query(
        query_texts=[keywords],
        n_results=10,
        include=["metadatas", "documents", "distances"]
    )
    
    print("\n=== РЕЗУЛЬТАТЫ ПОИСКА НОВЫХ КНИГ ===")
    if not results["documents"][0]:
        print("❌ НОВЫЕ КНИГИ НЕ НАЙДЕНЫ В БАЗЕ! Они не были проиндексированы.")
    else:
        print("✅ Новые книги найдены в базе:")
        for i, (doc, meta, dist) in enumerate(zip(results["documents"][0], results["metadatas"][0], results["distances"][0])):
            source = meta.get("source", "unknown")
            print(f"\n[{i+1}] Источник: {source} (Distance: {dist:.4f})")
            print(f"    Текст: {doc[:150].replace(chr(10), ' ')}...")
            
except ImportError as e:
    print(f"❌ Ошибка импорта: {e}. Убедитесь, что установлены chromadb и sentence-transformers.")
except Exception as e:
    print(f"❌ Ошибка при запросе: {e}")
    import traceback
    traceback.print_exc()
