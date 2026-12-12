"""Тест cbrapi — инфляция и ставка."""
import cbrapi

print("=" * 60)
print("Тест cbrapi")
print("=" * 60)

# 1. Ключевая ставка
print("\n--- Ключевая ставка ---")
try:
    df = cbrapi.get_key_rate('2023-01-01', '2026-10-19', period='M')
    print(df.head())
    print(f"Записей: {len(df)}")
except Exception as e:
    print(f"Ошибка ставки: {e}")

# 2. Инфляция
print("\n--- Инфляция ---")
try:
    # Проверим, есть ли метод для инфляции
    if hasattr(cbrapi, 'get_inflation'):
        df = cbrapi.get_inflation('2023-01-01', '2026-10-19', period='M')
        print(df.head())
        print(f"Записей: {len(df)}")
    else:
        print("Метод get_inflation не найден")
        print("Доступные методы:", [m for m in dir(cbrapi) if not m.startswith('_')])
except Exception as e:
    print(f"Ошибка инфляции: {e}")