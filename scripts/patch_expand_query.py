"""V4.3.1: rag.py — _expand_query: история только для коротких запросов (<3 слов).
Проблема: история перебивает текущий запрос (стек, Singleton).
Фикс: recent добавляется только если len(query.split()) < 3.
Идемпотентно. Бэкап: scripts/rag.py.bak.v431g
"""
import shutil
from pathlib import Path

RAG = Path("scripts/rag.py")
BAK = Path("scripts/rag.py.bak.v431g")

OLD = '''        # Последние 2 user-вопроса + текущий
        recent = user_msgs[-2:]
        return " ".join(recent + [query])
'''

NEW = '''        # V4.3.1: история только для коротких запросов (<3 слов), чтобы не перебивать тему
        if len(query.split()) >= 3:
            return query
        # Последние 2 user-вопроса + текущий
        recent = user_msgs[-2:]
        return " ".join(recent + [query])
'''


def main():
    if not RAG.exists():
        print(f"FAIL: {RAG} не найден")
        return 1
    src = RAG.read_text(encoding="utf-8")
    if "V4.3.1: история только для коротких запросов" in src:
        print("OK: V4.3.1 уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл 'recent = user_msgs[-2:]' блок")
        print("Пришли: Get-Content .\\scripts\\rag.py | Select-Object -Skip 223 -First 6")
        return 2
    if not BAK.exists():
        shutil.copy2(RAG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    RAG.write_text(src, encoding="utf-8")
    print(f"OK: {RAG} обновлён (_expand_query: история только для <3 слов)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())