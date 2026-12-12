"""V4.15d: батч OCR всех DJVU из data/inbox/djvu/."""
import sys
import subprocess
from pathlib import Path

ROOT = Path(".").resolve()
DJVU_DIR = ROOT / "data" / "inbox" / "djvu"
OCR_SCRIPT = ROOT / "scripts" / "ocr_djvu.py"


def classify(name):
    name_lower = name.lower()
    # 1. Финансы/экономика (приоритет — раньше coding)
    if any(k in name_lower for k in [
        "макро", "микро", "эконом", "финанс", "invest", "market",
        "macro", "micro", "econom", "ekonom", "makro", "mikro",
        "schiller", "matveeva", "хрипунова", "ставк", "валют",
        "курс", "акци", "облигац", "капитал", "деньг", "кредит",
        "налог", "бюджет", "статистик", "цикл"
    ]):
        return "knowledge_finance"
    # 2. Coding
    if any(k in name_lower for k in [
        "python", "pytрon", "программ", "django", "flask", "фласк",
        "keras", "машинн", "глубок", "нейросет", "алгоритм",
        "pyqt", "pycharm", "asyncio", "разработ", "веб-прилож",
        "кроссплатформенн", "мобильн", "настольн", "робот",
        "квантов", "химия", "вычислен", "scraping", "скрапинг",
        "парсинг", "биоинформатик", "математик", "научн"
    ]):
        return "knowledge_coding"
    return "knowledge_general"


djvu_files = sorted(DJVU_DIR.glob("*.djvu"))
print(f"Найдено DJVU: {len(djvu_files)}", flush=True)
ok = 0
fail = 0
for i, f in enumerate(djvu_files, 1):
    coll = classify(f.name)
    print(f"\n[{i}/{len(djvu_files)}] {f.name[:70]}", flush=True)
    print(f"  -> {coll}", flush=True)
    try:
        result = subprocess.run(
            [sys.executable, "-X", "utf8", str(OCR_SCRIPT), str(f), coll, "rus+eng"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        lines = [l for l in (result.stdout or "").split("\n") if l.strip()]
        for line in lines[-3:]:
            print(f"  {line}", flush=True)
        if result.returncode == 0:
            ok += 1
        else:
            fail += 1
            if result.stderr:
                print(f"  FAIL stderr: {result.stderr[:300]}", flush=True)
    except Exception as e:
        fail += 1
        print(f"  FAIL: {e}", flush=True)

print(f"\n=== ИТОГО: OK={ok}, FAIL={fail} ===", flush=True)