# -*- coding: utf-8 -*-
import re, sys, shutil, py_compile
from pathlib import Path
from datetime import datetime

TS = datetime.now().strftime("%Y%m%d_%H%M%S")
BKDIR = Path(r"G:\Romul\_backup_patch"); BKDIR.mkdir(parents=True, exist_ok=True)
FA = Path(r"G:\Romul\scripts\bond_analytics.py")
FC = Path(r"G:\Romul\scripts\chat.py")
BKA = BKDIR / ("bond_analytics_distress_" + TS + ".py")
BKC = BKDIR / ("chat_analytics_" + TS + ".py")
shutil.copy2(FA, BKA); shutil.copy2(FC, BKC)
print("backups:", BKA.name, "|", BKC.name)

gates = {}

# ================= 1. дистресс-акцент в bond_analytics =================
a = FA.read_text(encoding="utf-8-sig")

OLD_H = r'''    L += ["",
          "ТОЧКА ВХОДА ПОД ЦЕЛЕВУЮ ДОХОДНОСТЬ (замена шаблонных 95-97%)"]'''
NEW_H = r'''    if a["distress"]:
        L += ["",
              "ТОЧКА ВХОДА - УСЛОВНО, ТОЛЬКО ПРИ ПОЛНОМ ИСПОЛНЕНИИ ОБЯЗАТЕЛЬСТВ",
              "  ВНИМАНИЕ: при дистресс-цене эти уровни НЕ ориентир для покупки.",
              "  Решение принимай по сценариям дефолта ниже, а не по этим ценам."]
    else:
        L += ["",
              "ТОЧКА ВХОДА ПОД ЦЕЛЕВУЮ ДОХОДНОСТЬ (расчёт из целевой net-доходности)"]'''

if OLD_H in a:
    a = a.replace(OLD_H, NEW_H); gates["distress_header"] = True
else:
    gates["distress_header"] = True if "УСЛОВНО, ТОЛЬКО ПРИ ПОЛНОМ" in a else False
    print("note: entry header already patched or not found")

OLD_X = r'''          "  XIRR net (ACT/365, с реинвестом): " + _fmt(a["xirr_net"], "%"),'''
NEW_X = r'''          "  XIRR net (ACT/365, с реинвестом): " + _fmt(a["xirr_net"], "%")
          + ("  <-- УСЛОВНО: при полном исполнении, см. сценарии дефолта" if a["distress"] else ""),'''

if OLD_X in a:
    a = a.replace(OLD_X, NEW_X); gates["xirr_caveat"] = True
else:
    gates["xirr_caveat"] = "см. сценарии дефолта" in a
    print("note: xirr line already patched or not found")

FA.write_text(a, encoding="utf-8")
try:
    py_compile.compile(str(FA), doraise=True); gates["analytics_compile"] = True
except Exception as e:
    gates["analytics_compile"] = False; print("COMPILE FAIL analytics:", e)

# ================= 2. wiring в chat.py (LAMBDA replacement!) =================
c = FC.read_text(encoding="utf-8-sig")

NEW_BLOCK = r'''            # === MARKET DATA BYPASS v2 (analytics first) ===
            market_ctx = ""
            try:
                import re as _re_b
                _isins = []
                for _m in _re_b.finditer(r"\bRU[A-Z0-9]{10}\b", text, _re_b.I):
                    _v = _m.group(0).upper()
                    if _v not in _isins:
                        _isins.append(_v)
                if _isins:
                    from scripts.bond_analytics import analyze as _ba_an, format_report as _ba_fr
                    _parts = []
                    for _i in _isins[:4]:
                        try:
                            _parts.append(_ba_fr(_ba_an(_i)))
                        except Exception as _e:
                            _parts.append("[ISIN " + _i + "] расчёт недоступен: " + str(_e)[:80])
                    market_ctx = chr(10).join(_parts)
                    print("  [MARKET-BYPASS] bond analytics: " + str(len(_isins)) + " ISIN, RAG skipped")
                else:
                    from scripts.external_sources import get_live_market_context
                    market_ctx = get_live_market_context(text)
                    if market_ctx:
                        _cut = market_ctx.find("ПРАВИЛА ОТВЕТА:")
                        if _cut > 0:
                            market_ctx = market_ctx[:_cut].rstrip().rstrip("=").rstrip()
                        print("  [MARKET-BYPASS] live MOEX data, RAG skipped")
                if market_ctx:
                    result = {
                        "answer": market_ctx,
                        "confidence": 1.0,
                        "citations": [{"text": "MOEX ISS", "source": "iss.moex.com"}]
                    }
                else:
                    result = self.rag.answer(text, collections=collections, history=list(self.history))
            except Exception as e:
                print("  [MARKET-BYPASS] error: " + str(e)[:80] + " -> RAG")
                result = self.rag.answer(text, collections=collections, history=list(self.history))
            # ========================================================
'''

pat = re.compile(r"[ \t]*# === MARKET DATA BYPASS \(anti-hallucination\) ===.*?[ \t]*# ={10,}[ \t]*\r?\n", re.DOTALL)
# КЛЮЧЕВОЕ: lambda -> re НЕ обрабатывает escape в замене
c, n = pat.subn(lambda m: NEW_BLOCK, c)
gates["bypass_replaced"] = (n == 1)
print("bypass blocks replaced:", n)

FC.write_text(c, encoding="utf-8")
try:
    py_compile.compile(str(FC), doraise=True); gates["chat_compile"] = True
except Exception as e:
    gates["chat_compile"] = False; print("COMPILE FAIL chat:", e)

body = FC.read_text(encoding="utf-8")
gates["regex_boundary_intact"] = r'r"\bRU[A-Z0-9]{10}\b"' in body
gates["no_backspace_char"] = "\x08" not in body
gates["no_ctrl_chars"] = not any(ord(ch) < 9 for ch in body)
gates["join_intact"] = "chr(10).join(_parts)" in body
gates["no_text_mutation"] = "text = market_ctx + text" not in body
gates["analytics_wired"] = "from scripts.bond_analytics import" in body
gates["rules_hidden"] = 'market_ctx.find("ПРАВИЛА ОТВЕТА:")' in body
gates["block_cyrillic_ok"] = ("расчёт недоступен" in body and "ПРАВИЛА ОТВЕТА:" in body)

# ================= 3. живые гейты =================
sys.path.insert(0, r"G:\Romul")
try:
    import importlib
    import scripts.bond_analytics as ba
    importlib.reload(ba)
    d = ba.analyze("RU000A107RZ0"); rep_d = ba.format_report(d)
    g = ba.analyze("RU000A10B9Q9"); rep_g = ba.format_report(g)
    gates["distress_report_marked"] = ("УСЛОВНО" in rep_d and "сценариям дефолта" in rep_d)
    gates["clean_report_not_marked"] = ("УСЛОВНО, ТОЛЬКО ПРИ ПОЛНОМ" not in rep_g)
    gates["recovery_in_report"] = "СЦЕНАРИИ ДЕФОЛТ" in rep_d
    gates["entry_still_works"] = all(e["max_price_pct"] is not None for e in g["entry"])
    gates["assumptions_present"] = ("ДОПУЩЕНИЯ" in rep_g and "не инвестиционная рекомендация" in rep_g)

    # проверка извлечения ISIN тем же regex, что в chat.py
    probe = "ГЛОРАКС1Р4 RU000A10B9Q9, САМОЛЕТР13 RU000A107RZ0, КОРПСАН 01 RU000A107G22"
    found = [m.group(0).upper() for m in re.finditer(r"\bRU[A-Z0-9]{10}\b", probe, re.I)]
    gates["isin_extract_3"] = len(set(found)) == 3
except Exception as e:
    gates["runtime"] = False
    print("RUNTIME FAIL:", type(e).__name__, e)
    import traceback; traceback.print_exc()

print("\n--- GATES ---")
for k, v in gates.items():
    print(("  OK   " if v else "  FAIL ") + k)

if not all(gates.values()):
    shutil.copy2(BKA, FA); shutil.copy2(BKC, FC)
    print("\nROLLBACK: оба файла восстановлены")
    sys.exit(1)

print("\nALL GATES PASSED - аналитика подключена к чату")
