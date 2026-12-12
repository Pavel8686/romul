from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\chat.py")
text = TARGET.read_text(encoding="utf-8")

if "ConsolidatorV2" not in text:
    anchor = "# V4.0-PATCHED"
    insert = '''try:
    from scripts.consolidator_v2 import ConsolidatorV2
    _HAS_CONSOLIDATOR = True
except Exception as _e:
    _HAS_CONSOLIDATOR = False
    print(f"[WARN] ConsolidatorV2: {_e}")

'''
    text = text.replace(anchor, insert + anchor, 1)
    print("OK: импорт ConsolidatorV2")

# Команда /sleep в handle_command
if '"/sleep"' not in text:
    anchor = 'elif cmd == "/ask" and args and args[0] == "--active":'
    insert = '''elif cmd == "/sleep":
    if not _HAS_CONSOLIDATOR:
        print("[FAIL] ConsolidatorV2 не загружен")
    else:
        print("[SLEEP] Запуск консолидации...")
        c = ConsolidatorV2()
        report = c.sleep_cycle()
        print(f"[SLEEP] temp обработано: {report['temps_consolidated']}")
        print(f"[SLEEP] записей в replay: +{report['items_added']}")
        print(f"[SLEEP] replay_stats: {report['replay_stats']}")
        if report.get("errors"):
            print(f"[SLEEP] ошибки: {report['errors']}")
    continue
'''
    text = text.replace(anchor, insert + anchor, 1)
    print("OK: /sleep добавлен")

TARGET.write_text(text, encoding="utf-8")
import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")