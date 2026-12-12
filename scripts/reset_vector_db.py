"""
reset_vector_db.py
Полный сброс всех коллекций VectorStore (для смены метрики или тестов).
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from vector_store import VectorStore

vs = VectorStore()
print("Текущие коллекции:", vs.list_collections())
print("Документов:", vs.stats())
print()

confirm = input("Удалить ВСЕ коллекции? (yes/no): ")
if confirm.lower() == "yes":
    vs.reset_all()
    print("Готово.")
else:
    print("Отменено.")