"""V4.0.2: заменить result.get("chunks") -> result.get("citations") в chat.py.
Использует full_text (если есть) или text (обрезанный до 300).
Идемпотентно. Бэкап: scripts/chat.py.bak.v4.citations
"""
import shutil
from pathlib import Path

CHAT = Path("scripts/chat.py")
BAK = Path("scripts/chat.py.bak.v4.citations")

OLD = '''                else:
                    chunks = result.get("chunks") or []
                    texts = [c.get("text", "") for c in chunks if c.get("text")]
'''

NEW = '''                else:
                    # V4.0.2: RAG возвращает фрагменты под ключом "citations".
                    # full_text — полный chunk (V4.0.2 в rag.py), text — обрезан до 300.
                    chunks = result.get("citations") or []
                    texts = [
                        (c.get("full_text") or c.get("text") or "")
                        for c in chunks
                    ]
                    texts = [t for t in texts if t]
'''

def main():
    if not CHAT.exists():
        print(f"FAIL: {CHAT} не найден")
        return 1
    src = CHAT.read_text(encoding="utf-8")

    if 'result.get("citations")' in src and 'result.get("chunks")' not in src:
        print("OK: патч уже применён (citations вместо chunks)")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл оригинальный блок result.get(\"chunks\")")
        print("Пришли: Select-String -Path .\\scripts\\chat.py -Pattern 'chunks' -Context 2,4")
        return 2

    if not BAK.exists():
        shutil.copy2(CHAT, BAK)
        print(f"Бэкап: {BAK}")

    src = src.replace(OLD, NEW, 1)
    CHAT.write_text(src, encoding="utf-8")
    print(f"OK: {CHAT} обновлён (result.get('citations') + full_text)")
    print("\nПроверка: python -m py_compile .\\scripts\\chat.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())