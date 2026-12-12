import sys
from pathlib import Path

F = Path(r"G:\Romul\scripts\external_sources.py")
src = F.read_text(encoding="utf-8")

# Находим функцию get_live_market_context и удаляем её
start_marker = "\ndef get_live_market_context("
if start_marker not in src:
    print("Function not found, skipping")
    sys.exit(0)

# Находим конец функции (следующая функция или конец файла)
start_idx = src.find(start_marker)
# Ищем следующую функцию или конец файла
next_func = src.find("\ndef ", start_idx + 1)
if next_func == -1:
    end_idx = len(src)
else:
    end_idx = next_func

# Удаляем старую функцию
src = src[:start_idx] + src[end_idx:]

# Добавляем новую функцию с правильными UTF-8 строками
NEW_FUNC = '''
def get_live_market_context(query):
    """Ищет тикеры/ISIN в запросе и возвращает блок с реальными данными MOEX."""
    isin_match = re.search(r'RU[A-Z0-9]{9}', query, re.IGNORECASE)
    tickers = ['LKOH', 'SBER', 'GAZP', 'YDEX', 'IMOEX', 'RTSI']
    ticker_match = [t for t in tickers if t in query.upper()]
    
    if not (isin_match or ticker_match):
        return ""
        
    context_parts = []
    current_date = datetime.now().strftime("%d.%m.%Y")
    
    if isin_match:
        isin = isin_match.group(0).upper()
        context_parts.append(
            "[СИСТЕМНОЕ ПРЕДУПРЕЖДЕНИЕ] Обнаружен ISIN: " + isin + 
            ". Если точных данных по этому ISIN ниже нет, ответь: "
            "'У меня нет актуальных рыночных данных по ISIN " + isin + 
            " в реальном времени'. Не выдумывай эмитентов или цены."
        )
        
    for t in ticker_match:
        try:
            if t in ['IMOEX', 'RTSI']:
                data = index_snapshot(t, days=30)
                if data.get("n", 0) > 0:
                    context_parts.append(
                        "АКТУАЛЬНЫЕ ДАННЫЕ MOEX (" + current_date + ") для индекса " + t + 
                        ": Последняя цена=" + str(data.get('last')) + 
                        ", Доходность (CAGR)=" + "{:.2f}".format(data.get('cagr', 0)*100) + 
                        "%, Волатильность=" + "{:.2f}".format(data.get('sigma_annual', 0)*100) + "%"
                    )
                else:
                    context_parts.append("АКТУАЛЬНЫЕ ДАННЫЕ MOEX для " + t + ": Нет данных за последние 30 дней.")
            else:
                data = share_snapshot(t, days=30)
                if data.get("n", 0) > 0:
                    context_parts.append(
                        "АКТУАЛЬНЫЕ ДАННЫЕ MOEX (" + current_date + ") для акции " + t + 
                        ": Последняя цена=" + str(data.get('last')) + " руб." +
                        ", Доходность (CAGR)=" + "{:.2f}".format(data.get('cagr', 0)*100) + 
                        "%, Волатильность=" + "{:.2f}".format(data.get('sigma_annual', 0)*100) + "%"
                    )
                else:
                    context_parts.append("АКТУАЛЬНЫЕ ДАННЫЕ MOEX для " + t + ": Нет данных за последние 30 дней.")
        except Exception as e:
            context_parts.append("АКТУАЛЬНЫЕ ДАННЫЕ MOEX для " + t + ": Ошибка получения (" + str(e)[:60] + ")")
            
    if not context_parts:
        return ""
    
    header = "=" * 70
    lines = ["", header, "ЖЕСТКИЙ КОНТЕКСТ РЕАЛЬНЫХ ДАННЫХ (MOEX ISS)"]
    lines.extend(context_parts)
    lines.extend([
        "ПРАВИЛО: Используй ТОЛЬКО эти цифры для ответов о ценах и доходности. "
        "Если пользователь называет другие цифры или просит прогноз без данных, "
        "укажи на расхождение или скажи, что данных недостаточно. "
        "ЗАПРЕЩЕНО выдумывать названия компаний или цены.",
        header, ""
    ])
    return "\\n".join(lines)
'''

src = src.rstrip() + NEW_FUNC
F.write_text(src, encoding="utf-8")
print("✅ Function rewritten with UTF-8 encoding")

# Проверка компиляции
import py_compile
py_compile.compile(str(F), doraise=True)
print("✅ File compiles successfully")
