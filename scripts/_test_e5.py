import sys
sys.path.insert(0, "G:/Romul/scripts")
from embedder import Embedder

e = Embedder(model_key="large")
print("is_e5:", e._is_e5)
print("model_name:", e.model_name)
print("dim:", e.dimension())
v1 = e.embed("тест запроса")
print("embed len:", len(v1))
v2 = e.embed_batch(["тест документа"])
print("embed_batch len:", len(v2), "x", len(v2[0]))