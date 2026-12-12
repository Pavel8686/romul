"""V4.0: идемпотентный патч scripts/chat.py — Saiga-7B (instruct).
Вносит:
  1. Импорт llm_instruct (try/except, graceful fallback)
  2. /generate-instruct <prompt>
  3. /ask --llm <вопрос> (RAG + Saiga-пересказ, fallback на extract)
  4. Две строки в /help
Безопасно: перед правкой делает бэкап chat.py.bak.v4, при повторном
запуске — обнаруживает маркер "# V4.0-PATCHED" и выходит.
"""
import re
import shutil
import sys
from pathlib import Path

CHAT = Path("scripts/chat.py")
BAK = Path("scripts/chat.py.bak.v4")
MARKER = "# V4.0-PATCHED"

# ---------- 1. Импорт llm_instruct ----------
IMPORT_BLOCK = f"""
# {MARKER[2:]}: instruct-LLM (Saiga-7B GGUF). Ленивая загрузка.
try:
    from llm_instruct import (
        generate as llm_generate,
        generate_rag,
        is_available as llm_available,
    )
    _HAS_LLM = True
except Exception as _e:
    _HAS_LLM = False
    llm_generate = generate_rag = llm_available = None
"""

# ---------- 2. /generate-instruct ----------
GEN_INSTRUCT = '''
        elif cmd == "/generate-instruct":
            if not args:
                print("Использование: /generate-instruct <промт>")
                return
            if not _HAS_LLM:
                print("  [GGUF не найден: models/v4.0/saiga-7b.Q4_K_M.gguf]")
                print("  [Скачай через scripts/download_saiga.py или задай ROMUL_GGUF]")
                return
            prompt = " ".join(args)
            print(f"  [Saiga-7B, ~8 tok/s, 256 токенов ≈ 30 сек...]")
            t0 = time.time()
            try:
                text = llm_generate(prompt, max_tokens=256, temperature=0.7, top_p=0.9)
            except Exception as e:
                print(f"  [ошибка генерации: {e}]")
                return
            print(f"  [{time.time()-t0:.1f}s]")
            print(text)
'''

# ---------- 3. /ask с --llm ----------
ASK_OLD = '''        elif cmd == "/ask":
            if not args:
                print("Использование: /ask <вопрос>")
                return
            query = " ".join(args)
            # Router определяет коллекции
            route = self.router.classify(query)
            print(f"  [Router: {route['category']} "
                  f"(conf={route['confidence']}, {route['method']})]")
            collections = route["collections"] or None
            # V3.20: передаём историю в RAG
            result = self.rag.answer(query, collections=collections, history=list(self.history))
            self.rag.format_answer(result)
            # V3.20: записываем в историю (только этот запрос — команда /ask)
            self.history.append({"role": "user", "text": query})
            # V3.20: запомнили успешную коллекцию для fallback
            if route["collections"]:
                self._last_collections = route["collections"]
            answer_text = result.get("answer") or result.get("text") or ""
            if answer_text:
                self.history.append({"role": "assistant", "text": answer_text})
'''

ASK_NEW = '''        elif cmd == "/ask":
            # V4.0: флаг --llm → RAG + Saiga-7B пересказ
            use_llm = False
            ask_args = list(args)
            if ask_args and ask_args[0] == "--llm":
                use_llm = True
                ask_args = ask_args[1:]
            if not ask_args:
                print("Использование: /ask [--llm] <вопрос>")
                return
            query = " ".join(ask_args)
            # Router определяет коллекции
            route = self.router.classify(query)
            print(f"  [Router: {route['category']} "
                  f"(conf={route['confidence']}, {route['method']})]")
            collections = route["collections"] or None
            # V3.20: передаём историю в RAG
            result = self.rag.answer(query, collections=collections, history=list(self.history))

            if use_llm:
                # V4.0: RAG-контекст + Saiga-7B пересказ
                if not _HAS_LLM:
                    print("  [GGUF не найден — показываю extract-режим]")
                    self.rag.format_answer(result)
                else:
                    chunks = result.get("chunks") or []
                    texts = [c.get("text", "") for c in chunks if c.get("text")]
                    if not texts:
                        print("  [нет chunks для пересказа — extract-режим]")
                        self.rag.format_answer(result)
                    else:
                        print(f"  [Saiga-7B пересказ {len(texts)} chunks, "
                              f"~8 tok/s, 300 токенов ≈ 40 сек...]")
                        t0 = time.time()
                        gen_text = ""
                        try:
                            gen_text = generate_rag(query, texts, max_tokens=300, temperature=0.3)
                        except Exception as e:
                            print(f"  [ошибка генерации: {e}] — extract-режим]")
                            self.rag.format_answer(result)
                        if gen_text:
                            print(f"  [{time.time()-t0:.1f}s]")
                            print(gen_text)
                            print(f"  [conf: base={result.get('base_confidence', 0):.3f}]")
            else:
                self.rag.format_answer(result)

            # V3.20: записываем в историю (только этот запрос — команда /ask)
            self.history.append({"role": "user", "text": query})
            # V3.20: запомнили успешную коллекцию для fallback
            if route["collections"]:
                self._last_collections = route["collections"]
            answer_text = result.get("answer") or result.get("text") or ""
            if answer_text:
                self.history.append({"role": "assistant", "text": answer_text})
'''

# ---------- 4. /help — 2 строки ----------
HELP_ANCHOR = "  /generate-llm <старт>        — сгенерировать текст (rugpt3small)"
HELP_NEW_LINE1 = "  /generate-instruct <промт>   — Saiga-7B: генерация (v4.0, ~8 tok/s, 30 сек)"
ASK_HELP_ANCHOR = "  /ask <вопрос>                — ответ с опорой на знания"
ASK_HELP_NEW = "  /ask --llm <вопрос>          — RAG + Saiga-7B пересказ (v4.0, ~40 сек)"


def patch(src: str) -> tuple[str, list[str]]:
    """Возвращает (новый_src, список_применённых_правок)."""
    applied = []
    out = src

    # 0. Маркер уже стоит?
    if MARKER in out:
        return out, ["уже пропатчен (маркер найден) — правки не требуются"]

    # 1. Импорт — после последнего "import ..." в начале файла.
    # Ищем первый блок импортов, вставляем после строки с "from core" или последнего import.
    if "_HAS_LLM" not in out:
        # найдём конец первого блока импортов: первая пустая строка после строк import/from
        lines = out.splitlines(keepends=True)
        last_import_idx = -1
        for i, ln in enumerate(lines[:120]):
            s = ln.strip()
            if s.startswith("import ") or s.startswith("from "):
                last_import_idx = i
        if last_import_idx == -1:
            return out, ["FAIL: не нашёл блок импортов — патч не применён"]
        insert_at = sum(len(x) for x in lines[: last_import_idx + 1])
        out = out[:insert_at] + IMPORT_BLOCK + out[insert_at:]
        applied.append("1. импорт llm_instruct добавлен")

    # 2. /generate-instruct — после /generate-llm
    if "/generate-instruct" not in out:
        anchor = '        elif cmd == "/unknown":'
        if anchor not in out:
            return out, applied + ["FAIL: не нашёл '/unknown' — /generate-instruct не вставлен"]
        out = out.replace(anchor, GEN_INSTRUCT + "\n" + anchor, 1)
        applied.append("2. /generate-instruct добавлен")
    else:
        applied.append("2. /generate-instruct уже есть")

    # 3. /ask — заменить целиком
    if ASK_OLD in out:
        out = out.replace(ASK_OLD, ASK_NEW, 1)
        applied.append("3. /ask --llm применён")
    elif "use_llm = False" in out and "--llm" in out:
        applied.append("3. /ask --llm уже есть")
    else:
        return out, applied + ["FAIL: не нашёл оригинальный /ask — замена не сделана"]

    # 4. /help — 2 строки
    if HELP_NEW_LINE1 not in out:
        if HELP_ANCHOR in out:
            out = out.replace(HELP_ANCHOR, HELP_ANCHOR + "\n" + HELP_NEW_LINE1, 1)
            applied.append("4a. /help: /generate-instruct добавлен")
        else:
            applied.append("4a. FAIL: не нашёл '/generate-llm' в /help")
    else:
        applied.append("4a. /help: /generate-instruct уже есть")

    if ASK_HELP_NEW not in out:
        if ASK_HELP_ANCHOR in out:
            out = out.replace(ASK_HELP_ANCHOR, ASK_HELP_ANCHOR + "\n" + ASK_HELP_NEW, 1)
            applied.append("4b. /help: /ask --llm добавлен")
        else:
            applied.append("4b. FAIL: не нашёл '/ask <вопрос>' в /help")
    else:
        applied.append("4b. /help: /ask --llm уже есть")

    # Ставим маркер в самом верху (после docstring/импортов — в начало)
    if MARKER not in out:
        out = MARKER + "\n" + out
        applied.append("0. маркер # V4.0-PATCHED установлен")

    return out, applied


def main():
    if not CHAT.exists():
        print(f"FAIL: {CHAT} не найден")
        return 1
    src = CHAT.read_text(encoding="utf-8")
    new_src, applied = patch(src)

    for a in applied:
        print("  " + a)

    if any(a.startswith("FAIL") for a in applied):
        print("\nПатч НЕ применён (есть FAIL). chat.py не изменён.")
        return 2

    if new_src == src:
        print("\nИзменений нет — chat.py уже актуален.")
        return 0

    # бэкап
    if not BAK.exists():
        shutil.copy2(CHAT, BAK)
        print(f"\nБэкап: {BAK}")
    else:
        print(f"\nБэкап уже есть: {BAK}")

    CHAT.write_text(new_src, encoding="utf-8")
    print(f"OK: {CHAT} обновлён ({len(new_src)} B)")
    print("\nДальше:")
    print("  python -m py_compile scripts\\chat.py")
    print("  python tests\\regression_v3.28.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())