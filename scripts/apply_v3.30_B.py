"""
scripts/apply_v3.30_B.py
v3.30 шаг B: лемматизация BM25 (pymorphy3) в scripts\rag.py.

- Вставка на уровень модуля (между импортами и class RAG):
    _LEMMA_CACHE, _MORPH, _lemmatize(word)
- Замена метода _tokenize (rag.py:160–163) на версию с лемматизацией.
- Кэш лемм (dict) — обязателен: BM25 строится на 65k+ док, без кэша
  первый rebuild = ~20-30 сек, с кэшем — 2-4 сек после прогрева.
- pymorphy3 импортируется ЛЕНИВО (внутри _lemmatize) — если нет, fallback word.
- CRLF-safe. ast.parse до записи. Откат из .bak_v3.30_B при ошибке.

Запуск:  python scripts\apply_v3.30_B.py
"""
import ast
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAG = ROOT / "scripts" / "rag.py"
BAK = ROOT / "scripts" / "rag.py.bak_v3.30_B"


def read_source(path: Path):
    raw = path.read_bytes()
    has_bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    had_crlf = "\r\n" in text
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text, has_bom, had_crlf


def write_source(path: Path, text: str, has_bom: bool, had_crlf: bool):
    if had_crlf:
        text = text.replace("\n", "\r\n")
    data = text.encode("utf-8")
    if has_bom:
        data = b"\xef\xbb\xbf" + data
    path.write_bytes(data)


def guard(cond, msg):
    if not cond:
        print(f"  X GUARD: {msg}")
        sys.exit(1)
    print(f"  OK {msg}")


def restore():
    if BAK.exists():
        shutil.copy2(BAK, RAG)
        print(f"  rollback {RAG.name} from .bak")


# --- старый _tokenize (факт из rag.py:160–163) ---
OLD_TOKENIZE = (
    '    def _tokenize(self, text):\n'
    '        """Простая токенизация для BM25: lowercase + split по не-буквам."""\n'
    '        import re\n'
    '        return re.findall(r\'\\w+\', text.lower())\n'
)

# --- новый _tokenize ---
NEW_TOKENIZE = (
    '    def _tokenize(self, text):\n'
    '        """v3.30-B: токенизация с лемматизацией (pymorphy3).\n'
    '\n'
    '        ставка / ставки / ставку / ставке → \'ставка\'.\n'
    '        Кэш лемм на уровне модуля — иначе BM25 на 65k+ док станет\n'
    '        очень медленным при первом построении.\n'
    '        """\n'
    '        import re\n'
    '        words = re.findall(r\'\\w+\', text.lower())\n'
    '        return [_lemmatize(w) for w in words]\n'
)

# --- модульный блок: кэш + singleton + функция ---
MODULE_BLOCK = (
    '\n'
    '# =========================================================\n'
    '# v3.30-B: лемматизация для BM25 (pymorphy3)\n'
    '# =========================================================\n'
    '_LEMMA_CACHE = {}\n'
    '_MORPH = None\n'
    '\n'
    '\n'
    'def _lemmatize(word):\n'
    '    """Лемма слова через pymorphy3 с кэшем.\n'
    '\n'
    '    Fallback: word как есть (если pymorphy3 не установлен или ошибка).\n'
    '    """\n'
    '    global _MORPH\n'
    '    if not word:\n'
    '        return word\n'
    '    cached = _LEMMA_CACHE.get(word)\n'
    '    if cached is not None:\n'
    '        return cached\n'
    '    try:\n'
    '        if _MORPH is None:\n'
    '            from pymorphy3 import MorphAnalyzer\n'
    '            _MORPH = MorphAnalyzer()\n'
    '        lemma = _MORPH.parse(word)[0].normal_form\n'
    '    except Exception:\n'
    '        lemma = word\n'
    '    _LEMMA_CACHE[word] = lemma\n'
    '    return lemma\n'
    '\n'
)

# Якорь: перед class RAG:
ANCHOR_CLASS = 'class RAG:'


def main():
    print("=" * 70)
    print("apply_v3.30_B.py - лемматизация BM25 (pymorphy3)")
    print("=" * 70)

    print("\n[Guard до]")
    guard(RAG.exists(), f"{RAG} exists")

    # Проверить, что pymorphy3 установлен
    try:
        import pymorphy3  # noqa
        print("  OK pymorphy3 установлен")
    except ImportError:
        print("  X GUARD: pymorphy3 НЕ установлен")
        print("    Установи: D:\\Romul\\romul-env\\Scripts\\pip.exe install pymorphy3")
        sys.exit(1)

    text, has_bom, had_crlf = read_source(RAG)
    original = text
    print(f"  read: {len(text)} chars, BOM={has_bom}, CRLF={had_crlf}")

    print("\n[Guard содержимого]")
    guard(ANCHOR_CLASS in text, f"якорь '{ANCHOR_CLASS}' найден")
    guard("def _tokenize(self, text):" in text, "старый _tokenize присутствует")
    guard(OLD_TOKENIZE in text, "тело старого _tokenize найдено (точно)")
    guard("_LEMMA_CACHE" not in text, "_LEMMA_CACHE отсутствует (не дублируем)")
    guard("def _lemmatize(word):" not in text, "_lemmatize отсутствует (не дублируем)")

    print("\n[Патч 1: модульный блок]")
    # Вставляем MODULE_BLOCK перед `class RAG:`
    idx = text.find(ANCHOR_CLASS)
    guard(idx > 0, f"позиция {ANCHOR_CLASS} = {idx}")
    text = text[:idx] + MODULE_BLOCK + text[idx:]
    guard("def _lemmatize(word):" in text, "_lemmatize вставлен на уровень модуля")
    guard("_LEMMA_CACHE = {}" in text, "_LEMMA_CACHE вставлен")

    print("\n[Патч 2: новый _tokenize]")
    text = text.replace(OLD_TOKENIZE, NEW_TOKENIZE, 1)
    guard("return [_lemmatize(w) for w in words]" in text, "новый _tokenize вставлен")

    print("\n[Проверка ast.parse]")
    try:
        ast.parse(text)
        print("  OK ast.parse")
    except SyntaxError as e:
        print(f"  X SyntaxError: {e}")
        restore()
        sys.exit(1)

    # Бэкап и запись
    shutil.copy2(RAG, BAK)
    print(f"\n[Backup] OK {BAK.name}")

    write_source(RAG, text, has_bom, had_crlf)
    print(f"  OK written {RAG.name}: {len(original)} -> {len(text)} chars (CRLF={had_crlf})")

    print("\n" + "=" * 70)
    print("DONE: B applied (BM25 lemmatization).")
    print("=" * 70)
    print("""
Дальше:
  python scripts\\chat.py
  > /bm25-rebuild
  > /ask что такое ставка
  > /ask что такое ставки
  > /ask что такое ставку
  > /bm25-rebuild
  > /quit

Ожидаемо:
  - 1-й /bm25-rebuild медленнее (~10-20 сек, прогрев кэша лемм)
  - 2-й /bm25-rebuild быстрее (~3-5 сек, кэш горячий)
  - /ask ставка / ставки / ставку -> ОДИН И ТОТ ЖЕ топ-1

Откат:
  copy scripts\\rag.py.bak_v3.30_B scripts\\rag.py
""")


if __name__ == "__main__":
    main()