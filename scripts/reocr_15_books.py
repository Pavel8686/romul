"""V4.14h: восстановить 15 книг через OCR (правильные коллекции)."""
import sys
import subprocess
from pathlib import Path

ROOT = Path(".").resolve()

# (stem_part, target_collection)
BOOKS = [
    # FINANCE
    ("Makkonell_Ekonomix_1", "knowledge_finance"),
    ("Makkonell_Ekonomix_2", "knowledge_finance"),
    ("Makroekonomika_Agapova_Seregina", "knowledge_finance"),
    ("Pindai_774_k_Mikroekonomika", "knowledge_finance"),
    ("Аналитические методы принятия решений в институциональной", "knowledge_finance"),
    ("Исследование различий в темпах экономического роста", "knowledge_finance"),
    ("Конкурентоспособность России в 90-е годы", "knowledge_finance"),
    ("Практикум по математической статистике", "knowledge_finance"),
    ("Экономические циклы в промышленном производстве", "knowledge_finance"),
    # CODING
    ("Practical Programming_ An Introduction to Computer Science", "knowledge_coding"),
    ("Principles of programming languages", "knowledge_coding"),
    ("Programming Machine Learning", "knowledge_coding"),
    ("Библиотека Keras", "knowledge_coding"),
    ("Мультиагентное обучение с подкреплением", "knowledge_coding"),
    ("Простой Pytрon просто с ноля", "knowledge_coding"),
]


def find_pdf(stem_part):
    for base in [ROOT / "data" / "inbox" / "scans" / "processed",
                 ROOT / "data" / "inbox" / "scans",
                 ROOT / "data" / "inbox" / "processed"]:
        if not base.exists():
            continue
        for p in base.rglob("*.pdf"):
            if stem_part.lower() in p.stem.lower():
                return p
    return None


print("=== Найдено PDF ===")
tasks = []
for stem, coll in BOOKS:
    pdf = find_pdf(stem)
    if pdf:
        print(f"  OK: {stem[:50]} -> {coll}")
        tasks.append((pdf, coll))
    else:
        print(f"  MISS: {stem[:50]}")

print(f"\n=== OCR {len(tasks)} книг (это займёт ~2-5 ч) ===\n")

ok = 0
fail = 0
for i, (pdf, coll) in enumerate(tasks, 1):
    print(f"\n[{i}/{len(tasks)}] {pdf.name[:70]}")
    print(f"  -> {coll}")
    try:
        result = subprocess.run(
            [sys.executable, "-X", "utf8", "scripts/ocr_scan_pdf.py", str(pdf), coll, "rus+eng"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        lines = (result.stdout or "").split("\n")
        # Последние 5 строк (Chunks + OK)
        tail = [l for l in lines[-6:] if l.strip()]
        for line in tail:
            print(f"  {line}")
        if result.returncode == 0:
            ok += 1
        else:
            fail += 1
            if result.stderr:
                print(f"  FAIL stderr: {result.stderr[:300]}")
    except Exception as e:
        fail += 1
        print(f"  FAIL: {e}")

print(f"\n=== ИТОГО: OK={ok}, FAIL={fail} ===")