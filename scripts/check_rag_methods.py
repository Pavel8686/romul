"""V4.3.1: список методов RAG."""
import sys
sys.path.insert(0, "scripts")
from rag import RAG

r = RAG(".")
methods = [m for m in dir(r) if not m.startswith("__")]
print("RAG methods:")
for m in methods:
    print(f"  {m}")