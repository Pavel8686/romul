"""
scripts/apply_v3.30_router.py
v3.30 (фикс Router): keyword-матчинг по корню + корни в FINANCE_KEYWORDS
+ порог 0.5 (было 0.7) + /2 (было /3).

Проблема (v3.30 B прогон):
  /route-test "ставку" -> coding (conf=0.679, embedding) — нестабильно,
  потому что keyword-матчинг = set & set (точные словоформы),
  "ставки" / "ставку" не совпадают с "ставка" в FINANCE_KEYWORDS.
  FINANCE_KEYWORDS содержит смесь корней ("валют") и словоформ ("ставка").
  Порог keyword 0.7 — почти никогда не достигается (1 хит = 0.333).

Решение:
  - матчинг по подстроке: "ставк" in "ставку" -> True.
  - FINANCE_KEYWORDS -> корни (ставк, инфляц, ключев, ...).
  - confidence = hits / 2 (было / 3), порог 0.5 (было 0.7).

Запуск:  python scripts\apply_v3.30_router.py
"""
import ast
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROUTER = ROOT / "scripts" / "router.py"
BAK = ROOT / "scripts" / "router.py.bak_v3.30_router"


def read_source(path):
    raw = path.read_bytes()
    has_bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    had_crlf = "\r\n" in text
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text, has_bom, had_crlf


def write_source(path, text, has_bom, had_crlf):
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
        shutil.copy2(BAK, ROUTER)
        print(f"  rollback {ROUTER.name}")


# =========================================================
# Старые блоки (из router.py, факт)
# =========================================================

OLD_FINANCE = (
    'FINANCE_KEYWORDS = {\n'
    '    "акция", "облигация", "rsi", "macd", "ставка", "инфляция",\n'
    '    "валют", "рубл", "доллар", "евро", "биржа", "трейд",\n'
    '    "инвест", "вклад", "депозит", "прибыль", "убыток", "риск",\n'
)

NEW_FINANCE = (
    'FINANCE_KEYWORDS = {\n'
    '    # v3.30-router: все корни (матчинг по подстроке)\n'
    '    "акци", "облигаци", "rsi", "macd", "ставк", "инфляц",\n'
    '    "валют", "рубл", "доллар", "евро", "бирж", "трейд",\n'
    '    "инвест", "вклад", "депозит", "прибыл", "убыт", "риск",\n'
    '    "ключев", "цб", "ввп", "безработ", "курс", "процент",\n'
    '    "капитал", "портфел", "фьючерс", "опцион", "дивиденд",\n'
    '    "кредит", "банк", "денеж", "монетарн", "финанс",\n'
)

# Старый _classify_keywords (строки 133-164)
OLD_CLASSIFY = (
    '    def _classify_keywords(self, text):\n'
    '        """Простой подсчёт ключевых слов."""\n'
    '        tokens = set(re.findall(r"\\w+", text.lower()))\n'
    '\n'
    '        finance_hits = len(tokens & FINANCE_KEYWORDS)\n'
    '        coding_hits = len(tokens & CODING_KEYWORDS)\n'
    '\n'
    '        total_hits = finance_hits + coding_hits\n'
    '        if total_hits == 0:\n'
    '            return {"category": "unknown", "confidence": 0.0,\n'
    '                    "method": "keyword", "collections": []}\n'
    '\n'
    '        if finance_hits > coding_hits:\n'
    '            confidence = min(1.0, finance_hits / 3)\n'
    '            return {\n'
    '                "category": "finance",\n'
    '                "confidence": round(confidence, 3),\n'
    '                "method": "keyword",\n'
    '                "collections": ["knowledge_finance", "knowledge_general"],\n'
    '            }\n'
    '        elif coding_hits > finance_hits:\n'
    '            confidence = min(1.0, coding_hits / 3)\n'
    '            return {\n'
    '                "category": "coding",\n'
    '                "confidence": round(confidence, 3),\n'
    '                "method": "keyword",\n'
    '                "collections": ["knowledge_coding", "knowledge_general"],\n'
    '            }\n'
    '        else:\n'
    '            return {"category": "unknown", "confidence": 0.0,\n'
    '                    "method": "keyword", "collections": []}\n'
)

NEW_CLASSIFY = (
    '    def _classify_keywords(self, text):\n'
    '        """v3.30-router: подсчёт ключевых слов по КОРНЮ (подстрока).\n'
    '\n'
    '        "ставк" in "ставку" -> True, "ставк" in "ставки" -> True.\n'
    '        """\n'
    '        tokens = re.findall(r"\\w+", text.lower())\n'
    '\n'
    '        finance_hits = sum(\n'
    '            1 for kw in FINANCE_KEYWORDS\n'
    '            if any(kw in t for t in tokens)\n'
    '        )\n'
    '        coding_hits = sum(\n'
    '            1 for kw in CODING_KEYWORDS\n'
    '            if any(kw in t for t in tokens)\n'
    '        )\n'
    '\n'
    '        total_hits = finance_hits + coding_hits\n'
    '        if total_hits == 0:\n'
    '            return {"category": "unknown", "confidence": 0.0,\n'
    '                    "method": "keyword", "collections": []}\n'
    '\n'
    '        if finance_hits > coding_hits:\n'
    '            # v3.30-router: 1 хит = 0.5, 2 хита = 1.0 (было /3)\n'
    '            confidence = min(1.0, finance_hits / 2)\n'
    '            return {\n'
    '                "category": "finance",\n'
    '                "confidence": round(confidence, 3),\n'
    '                "method": "keyword",\n'
    '                "collections": ["knowledge_finance", "knowledge_general"],\n'
    '            }\n'
    '        elif coding_hits > finance_hits:\n'
    '            confidence = min(1.0, coding_hits / 2)\n'
    '            return {\n'
    '                "category": "coding",\n'
    '                "confidence": round(confidence, 3),\n'
    '                "method": "keyword",\n'
    '                "collections": ["knowledge_coding", "knowledge_general"],\n'
    '            }\n'
    '        else:\n'
    '            return {"category": "unknown", "confidence": 0.0,\n'
    '                    "method": "keyword", "collections": []}\n'
)

# Старый порог
OLD_THRESHOLD = '        if heuristic["confidence"] >= 0.7:\n            return heuristic\n'
NEW_THRESHOLD = '        if heuristic["confidence"] >= 0.5:\n            return heuristic\n'


def main():
    print("=" * 70)
    print("apply_v3.30_router.py - фикс keyword-матчинга Router")
    print("=" * 70)

    print("\n[Guard до]")
    guard(ROUTER.exists(), f"{ROUTER} exists")

    text, has_bom, had_crlf = read_source(ROUTER)
    original = text
    print(f"  read: {len(text)} chars, BOM={has_bom}, CRLF={had_crlf}")

    print("\n[Guard содержимого]")
    guard("FINANCE_KEYWORDS = {" in text, "FINANCE_KEYWORDS присутствует")
    guard("def _classify_keywords(self, text):" in text, "_classify_keywords присутствует")
    guard(OLD_FINANCE in text, "старый FINANCE_KEYWORDS найден")
    guard(OLD_CLASSIFY in text, "старый _classify_keywords найден")
    guard(OLD_THRESHOLD in text, "старый порог 0.7 найден")
    guard('v3.30-router' not in text, "v3.30-router ещё не применён (нет дубля)")

    print("\n[Патч 1: FINANCE_KEYWORDS -> корни]")
    text = text.replace(OLD_FINANCE, NEW_FINANCE, 1)
    guard('"ставк"' in text, "FINANCE_KEYWORDS: 'ставк' (корень)")

    print("\n[Патч 2: _classify_keywords -> матчинг по подстроке + /2]")
    text = text.replace(OLD_CLASSIFY, NEW_CLASSIFY, 1)
    guard('if any(kw in t for t in tokens)' in text, "_classify_keywords: по подстроке")
    guard('confidence = min(1.0, finance_hits / 2)' in text, "confidence: /2")

    print("\n[Патч 3: порог keyword 0.7 -> 0.5]")
    text = text.replace(OLD_THRESHOLD, NEW_THRESHOLD, 1)
    guard('if heuristic["confidence"] >= 0.5:' in text, "порог 0.5")

    print("\n[Проверка ast.parse]")
    try:
        ast.parse(text)
        print("  OK ast.parse")
    except SyntaxError as e:
        print(f"  X SyntaxError: {e}")
        restore()
        sys.exit(1)

    shutil.copy2(ROUTER, BAK)
    print(f"\n[Backup] OK {BAK.name}")

    write_source(ROUTER, text, has_bom, had_crlf)
    print(f"  OK written {ROUTER.name}: {len(original)} -> {len(text)} chars (CRLF={had_crlf})")

    print("\n" + "=" * 70)
    print("DONE: Router patched (keyword по корню).")
    print("=" * 70)
    print("""
Дальше:
  python scripts\\chat.py
  > /route-test что такое ставка
  > /route-test что такое ставки
  > /route-test что такое ставку
  > /route-test что такое ставке
  > /route-test что такое ключевая ставка
  > /route-test что такое валютный курс
  > /route-test напиши функцию на python
  > /quit

Ожидаемо: все ставк* -> finance (method=keyword), python -> coding (keyword).

Откат:
  copy scripts\\router.py.bak_v3.30_router scripts\\router.py
""")


if __name__ == "__main__":
    main()