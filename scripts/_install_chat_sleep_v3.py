from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\chat.py")
text = TARGET.read_text(encoding="utf-8")

if '"/sleep"' in text:
    print("SKIP: /sleep уже есть")
    raise SystemExit(0)

ANCHOR = '        if cmd in ("/quit", "/exit"):'
if ANCHOR not in text:
    print("[FAIL] не нашёл anchor 'if cmd in (\"/quit\", \"/exit\"):'")
    lines = text.splitlines()
    for i, l in enumerate(lines):
        if "quit" in l.lower() and "cmd" in l.lower():
            print(f"{i+1:4d}: {l}")
    raise SystemExit(1)

INSERT = '''        elif cmd == "/sleep":
            if not _HAS_CONSOLIDATOR:
                print("[FAIL] ConsolidatorV2 не загружен")
            else:
                print("[SLEEP] Запуск консолидации...")
                try:
                    c = ConsolidatorV2(root="G:/Romul")
                    report = c.sleep_cycle()
                    print(f"[SLEEP] temp обработано: {report['temps_consolidated']}")
                    print(f"[SLEEP] записей в replay: +{report['items_added']}")
                    print(f"[SLEEP] replay_stats: {report['replay_stats']}")
                    if report.get("errors"):
                        print(f"[SLEEP] ошибки: {report['errors']}")
                except Exception as e:
                    print(f"[SLEEP] ошибка: {e}")
            continue
'''

text = text.replace(ANCHOR, INSERT + ANCHOR, 1)
print("OK: /sleep вставлен перед /quit")

TARGET.write_text(text, encoding="utf-8")
import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")