"""
scripts/apply_v3.30_C2c_fix.py
v3.30 C2c-fix:
1. _hybrid_search: bm25_only -> "document" (для _compose_answer).
2. _compose_answer: 4 места r["document"] -> fallback r.get("document") or r.get("text").

Запуск:  python scripts\apply_v3.30_C2c_fix.py
"""
import ast
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAG = ROOT / "scripts" / "rag.py"
BAK = ROOT / "scripts" / "rag.py.bak_v3.30_C2c_fix"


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
        shutil.copy2(BAK, RAG)
        print(f"  rollback {RAG.name}")


# =========================================================
# Замена 1: bm25_only -> document (в _hybrid_search, C2c)
# =========================================================

OLD_BM25_APPEND = (
    '                    for j, bid in enumerate(got_ids):\n'
    '                        candidates.append({\n'
    '                            "id": bid,\n'
    '                            "text": got_docs[j] if j < len(got_docs) else "",\n'
    '                            "metadata": got_metas[j] if j < len(got_metas) else {},\n'
    '                            "distance": 1.0,\n'
    '                            "collection": c,\n'
    '                            "bm25_only": True,\n'
    '                        })\n'
)

NEW_BM25_APPEND = (
    '                    for j, bid in enumerate(got_ids):\n'
    '                        doc_text = got_docs[j] if j < len(got_docs) else ""\n'
    '                        candidates.append({\n'
    '                            "id": bid,\n'
    '                            "document": doc_text,\n'
    '                            "text": doc_text,\n'
    '                            "metadata": got_metas[j] if j < len(got_metas) else {},\n'
    '                            "distance": 1.0,\n'
    '                            "collection": c,\n'
    '                            "bm25_only": True,\n'
    '                        })\n'
)


# =========================================================
# Замены 2-5: _compose_answer — fallback document/text
# =========================================================

OLD_COMPOSE = (
    '    def _compose_answer(self, query, results):\n'
    '        if not self.use_llm:\n'
    '            best = results[0]["document"].strip()\n'
    '            if len(best) > 400:\n'
    '                best = best[:400] + "..."\n'
    '            return best\n'
    '\n'
    '        try:\n'
    '            from llm_generate import generate as llm_generate\n'
    '        except Exception as e:\n'
    '            print(f"  LLM недоступна: {e}. Fallback на extract.")\n'
    '            return results[0]["document"][:400]\n'
    '\n'
    '        context_parts = []\n'
    '        for i, r in enumerate(results[:5], 1):\n'
    '            context_parts.append(f"[{i}] {r[\'document\'][:300]}")\n'
    '        context = "\\n\\n".join(context_parts)\n'
)

NEW_COMPOSE = (
    '    def _compose_answer(self, query, results):\n'
    '        def _doc(r):\n'
    '            """v3.30-C2c-fix: document или text (для bm25_only)."""\n'
    '            return r.get("document") or r.get("text") or ""\n'
    '\n'
    '        if not self.use_llm:\n'
    '            best = _doc(results[0]).strip()\n'
    '            if len(best) > 400:\n'
    '                best = best[:400] + "..."\n'
    '            return best\n'
    '\n'
    '        try:\n'
    '            from llm_generate import generate as llm_generate\n'
    '        except Exception as e:\n'
    '            print(f"  LLM недоступна: {e}. Fallback на extract.")\n'
    '            return _doc(results[0])[:400]\n'
    '\n'
    '        context_parts = []\n'
    '        for i, r in enumerate(results[:5], 1):\n'
    '            context_parts.append(f"[{i}] {_doc(r)[:300]}")\n'
    '        context = "\\n\\n".join(context_parts)\n'
)

# Замена для fallback в LLM-ошибке (нижняя часть _compose_answer)
OLD_LLM_FALLBACK = '            return results[0]["document"][:400]\n'
NEW_LLM_FALLBACK = '            return _doc(results[0])[:400]\n'


def main():
    print("=" * 70)
    print("apply_v3.30_C2c_fix.py - bm25_only document + _compose_answer fallback")
    print("=" * 70)

    print("\n[Guard до]")
    guard(RAG.exists(), f"{RAG} exists")

    text, has_bom, had_crlf = read_source(RAG)
    original = text
    print(f"  read: {len(text)} chars, BOM={has_bom}, CRLF={had_crlf}")

    print("\n[Guard содержимого]")
    guard("v3.30-C2c" in text, "C2c применён (есть)")
    guard(OLD_BM25_APPEND in text, "bm25_only append найден (точно)")
    guard(OLD_COMPOSE in text, "_compose_answer найден (точно)")
    guard("v3.30-C2c-fix" not in text, "C2c-fix ещё не применён (нет дубля)")

    print("\n[Патч 1: bm25_only -> document]")
    text = text.replace(OLD_BM25_APPEND, NEW_BM25_APPEND, 1)
    guard('"document": doc_text' in text, "bm25_only: document добавлен")

    print("\n[Патч 2: _compose_answer fallback]")
    text = text.replace(OLD_COMPOSE, NEW_COMPOSE, 1)
    guard("v3.30-C2c-fix: document или text" in text, "_doc() helper вставлен")
    guard("best = _doc(results[0]).strip()" in text, "best через _doc")

    print("\n[Патч 3: LLM-fallback]")
    # Нижний fallback: заменяем только последнее вхождение
    # (первое уже заменено в NEW_COMPOSE)
    if OLD_LLM_FALLBACK in text:
        # Заменяем последнее вхождение (в конце _compose_answer)
        idx = text.rfind(OLD_LLM_FALLBACK)
        if idx >= 0:
            text = text[:idx] + NEW_LLM_FALLBACK + text[idx + len(OLD_LLM_FALLBACK):]
            guard(True, "LLM-fallback через _doc")
    else:
        print("  WARN: LLM-fallback не найден (возможно, уже заменён)")

    print("\n[Проверка ast.parse]")
    try:
        ast.parse(text)
        print("  OK ast.parse")
    except SyntaxError as e:
        print(f"  X SyntaxError: {e}")
        restore()
        sys.exit(1)

    shutil.copy2(RAG, BAK)
    print(f"\n[Backup] OK {BAK.name}")

    write_source(RAG, text, has_bom, had_crlf)
    print(f"  OK written {RAG.name}: {len(original)} -> {len(text)} chars (CRLF={had_crlf})")

    print("\n" + "=" * 70)
    print("DONE: C2c-fix applied.")
    print("=" * 70)
    print("""
Дальше:
  python scripts\\chat.py
  > /history-clear
  > /ask Что такое MACD?
  > /history-clear
  > /ask Что такое RSI?
  > /history-clear
  > /ask что такое ставка
  > /quit

Ожидаемо:
  - MACD -> книга ТА (dist < 0.4, confidence > 0.5)
  - RSI -> book_ta_v1 (dist < 0.4)
  - ставка -> ar_2012, dist=0.339, confidence=0.53 (как было)

Откат:
  copy scripts\\rag.py.bak_v3.30_C2c_fix scripts\\rag.py
""")


if __name__ == "__main__":
    main()