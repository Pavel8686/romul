"""
show_json.py
Красивый просмотр JSON с правильной кодировкой UTF-8.
Использование: python scripts/show_json.py containers/memory/container.json
"""
import json
import sys

if len(sys.argv) < 2:
    print("Использование: python scripts/show_json.py <путь_к_json>")
    sys.exit(1)

path = sys.argv[1]
with open(path, "r", encoding="utf-8") as f:
    data = json.load(f)

print(json.dumps(data, ensure_ascii=False, indent=2))