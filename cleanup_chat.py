import sys, shutil, py_compile
from pathlib import Path
from datetime import datetime

F = Path(r"G:\Romul\scripts\chat.py")
BK = Path(r"G:\Romul\_backup_patch\chat_cleanup_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".py")
BK.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(F, BK)
print("Backup:", BK)

src = F.read_text(encoding="utf-8-sig")

# Удаляем старую инъекцию (которая модифицирует text)
OLD_INJECT = """        # === MARKET DATA INJECTION (anti-hallucination gate) ===
        try:
            from scripts.external_sources import get_live_market_context
            market_ctx = get_live_market_context(text)
            if market_ctx:
                text = market_ctx + text
                print("  [🛡️ Market Data Injected: Real MOEX data prepended]")
        except Exception as e:
            pass  # Fallback to standard RAG
        # ========================================================"""

if OLD_INJECT in src:
    src = src.replace(OLD_INJECT, "")
    print("✅ Removed old injection (that modified 'text')")
else:
    print("⚠️ Old injection not found")

# Также удаляем дублирующую STRICT MODE инъекцию
STRICT_INJECT = """                # === MARKET DATA INJECTION v3 (STRICT MODE) ===
                try:
                    from scripts.external_sources import get_live_market_context
                    market_ctx = get_live_market_context(text)
                    if market_ctx:
                        strict_instruction = (
                            "\\n\\n[КРИТИЧЕСКАЯ ИНСТРУКЦИЯ ДЛЯ МОДЕЛИ]\\n"
                            "Ты получил АКТУАЛЬНЫЕ рыночные данные из надежного источника (MOEX ISS).\\n"
                            "Твоя задача: ответить на вопрос пользователя, ИСПОЛЬЗУЯ ТОЛЬКО эти данные.\\n"
                            "ЗАПРЕЩЕНО:\\n"
                            "1. Цитировать или добавлять информацию из других источников (RAG), если она противоречит этим данным.\\n"
                            "2. Выдумывать цены, доходности или названия компаний.\\n"
                            "3. Выводить бессвязный текст или фрагменты таблиц из базы знаний.\\n"
                            "Если в данных MOEX нет ответа на конкретный вопрос, честно скажи: 'В актуальных данных MOEX эта информация отсутствует'.\\n"
                            "[КОНЕЦ ИНСТРУКЦИИ]\\n\\n"
                        )
                        result['answer'] = market_ctx + strict_instruction + result.get('answer', '')
                        print("  [🛡️ Market Data Injected: STRICT MODE activated]")
                except Exception as e:
                    pass  # Fallback to original answer
                # ========================================================"""

if STRICT_INJECT in src:
    src = src.replace(STRICT_INJECT, "")
    print("✅ Removed STRICT MODE injection (duplicate)")
else:
    print("⚠️ STRICT MODE injection not found")

F.write_text(src, encoding="utf-8")
py_compile.compile(str(F), doraise=True)
print("✅ chat.py cleaned up successfully")
