"""
scripts/_clean_watcher_state_v2.py
v3.30 D: очищает из watcher_state.json["processed"] имена PDF,
которые физически есть в inbox/books, но НЕ в индексе.

Список: forex, psihologiya, 117639..., 31702914..., 5c7f...,
        Автоматизация (скан, можно не трогать).
"""
import json
from pathlib import Path

P = Path(r"D:\Romul\data\inbox\watcher_state.json")

TARGETS = [
    "forex-teoriya-psihologiya-praktika.pdf",
    "psihologiya-investirovaniya-kak-perestat-delat-gluposti-so-svoimi-den-gami.pdf",
    "117639_7d5ccd049346049e2627f20f6b30785f.pdf",
    "31702914b1bff12ce78d4029fdfd0cf7.pdf",
    "5c7f57742eb073c248d598066413f52c.pdf",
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
print(f"removed:")
for t in removed:
    print(f"  - {t}")