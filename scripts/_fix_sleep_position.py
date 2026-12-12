from pathlib import Path
import re

TARGET = Path(r"G:\Romul\scripts\chat.py")
text = TARGET.read_text(encoding="utf-8")

# 1. Найти INSERT (elif cmd == "/sleep": ... continue)
start = text.find('        elif cmd == "/sleep":')
if start == -1:
    print("[FAIL] /sleep не найден")
    raise SystemExit(1)
# Конец INSERT — строка с "continue" перед "if cmd in"
end_marker = '            continue\n'
end = text.find(end_marker, start)
if end == -1:
    print("[FAIL] continue не найден")
    raise SystemExit(1)
end += len(end_marker)

insert_block = text[start:end]
print(f"OK: найден INSERT, длина {len(insert_block)}")

# 2. Удалить INSERT из старого места
text = text[:start] + text[end:]

# 3. Найти "if cmd in (\"/quit\", \"/exit\"):" и его тело до следующего "elif"
anchor = '        if cmd in ("/quit", "/exit"):'
if anchor not in text:
    print("[FAIL] не нашёл /quit")
    raise SystemExit(1)

# 4. Заменить "if" на "if", добавить "elif /sleep" ПОСЛЕ тела /quit
# Тело /quit: 3 строки (print, self.running = False, пустая)
QUIT_BLOCK_OLD = '''        if cmd in ("/quit", "/exit"):
            print("Romul засыпает. До встречи.")
            self.running = False
'''

# Новый блок: /quit + /sleep как elif
QUIT_BLOCK_NEW = '''        if cmd in ("/quit", "/exit"):
            print("Romul засыпает. До встречи.")
            self.running = False

        elif cmd == "/sleep":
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
'''

if QUIT_BLOCK_OLD in text:
    text = text.replace(QUIT_BLOCK_OLD, QUIT_BLOCK_NEW, 1)
    print("OK: /sleep вставлен после /quit как elif")
else:
    print("[FAIL] не нашёл блок /quit — покажу контекст")
    idx = text.find(anchor)
    print(text[idx:idx+300])
    raise SystemExit(1)

TARGET.write_text(text, encoding="utf-8")
import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")
    lines = text.splitlines()
    if 0 < e.lineno <= len(lines):
        print(f"  {lines[e.lineno-1]!r}")