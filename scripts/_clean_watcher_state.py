"""
scripts/_clean_watcher_state.py
v3.30 C: убирает из watcher_state.json файлы, которые помечены как
'processed', но фактически не попали в knowledge_finance.

Сейчас: tehnicheskiy-analiz...pdf (нужен для MACD).
После очистки /inbox scan возьмёт его заново.
"""
import json
from pathlib import Path

P = Path(r"D:\Romul\data\inbox\watcher_state.json")
TARGETS = [
    "tehnicheskiy-analiz-f-yuchersnyh-rynkov-teoriya-i-praktika.pdf",
]

with open(P, "r", encoding="utf-8") as f:
    s = json.load(f)

before = len(s["processed"])
removed = []
for t in TARGETS:
    if t in s["processed"]:
        s["processed"].remove(t)
        removed.append(t)

with open(P, "w", encoding="utf-8") as f:
    json.dump(s, f, ensure_ascii=False, indent=2)

after = len(s["processed"])
print(f"before: {before}")
print(f"after:  {after}")
print(f"removed: {removed}")