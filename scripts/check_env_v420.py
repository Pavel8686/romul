# G:\Romul\scripts\check_env_v420.py
"""Проверка окружения Romul перед v4.20."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import chromadb
from core.embedder import Embedder
from core.vector_store import VectorStore

def main():
    print("Python:", sys.version)
    c = chromadb.PersistentClient(path="data/vector_db")
    cols = [(col.name, col.count()) for col in c.list_collections()]
    print("Collections:", cols)

    emb = Embedder()
    print("model_name:", emb.model_name)
    print("is_e5:", getattr(emb, "_is_e5", None))
    v = emb.embed("проверка")
    print("dim:", len(v))

    vs = VectorStore()
    res = vs.search("функция сложения двух чисел", k=3)
    print("search ok, hits:", len(res))

if __name__ == "__main__":
    main()