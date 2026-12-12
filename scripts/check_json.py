"""
check_json.py
Проверяет все JSON-файлы проекта Romul на валидность в UTF-8.
Запуск: python scripts/check_json.py
"""
import json
import os
from pathlib import Path

# Все JSON-файлы проекта (кроме models/ — там снимки)
SEARCH_DIRS = ["core", "containers"]
# Плюс корневой config (yaml — проверим отдельно)

def check_file(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            json.load(f)
        return True, None
    except UnicodeDecodeError as e:
        return False, f"Кодировка не UTF-8: {e}"
    except json.JSONDecodeError as e:
        return False, f"JSON битый: {e}"

def main():
    total = 0
    ok = 0
    failed = []

    for base in SEARCH_DIRS:
        for path in Path(base).rglob("*.json"):
            total += 1
            success, error = check_file(path)
            if success:
                ok += 1
                print(f"  OK  {path}")
            else:
                failed.append((path, error))
                print(f"  FAIL {path} — {error}")

    print()
    print("=" * 60)
    print(f"Проверено файлов: {total}")
    print(f"Успешно:          {ok}")
    print(f"Провалено:        {len(failed)}")
    print("=" * 60)

    if failed:
        print("\nПроблемные файлы:")
        for path, err in failed:
            print(f"  {path}")
            print(f"    → {err}")
        print("\nРешение: открыть в VS Code, сохранить как UTF-8.")
        print("Или в Блокноте: Файл → Сохранить как → Кодировка → UTF-8.")

if __name__ == "__main__":
    main()