import sys, json, urllib.request, ssl
from pathlib import Path

isin = "RU000A10B9Q9"
_CTX = ssl.create_default_context()
_CTX.check_hostname = False
_CTX.verify_mode = ssl.CERT_NONE

print(f"1. Поиск secid по ISIN: {isin}")
url1 = f"https://iss.moex.com/iss/securities.json?iss.meta=off&iss.only=securities&securities.columns=secid,shortname,isin,name&type=exchange_bond&q={isin}"
req1 = urllib.request.Request(url1, headers={"User-Agent": "romul-market/1.0"})
try:
    with urllib.request.urlopen(req1, timeout=10, context=_CTX) as r:
        data1 = json.loads(r.read().decode("utf-8"))
    
    sec_rows = data1.get("securities", {}).get("data", [])
    sec_cols = data1.get("securities", {}).get("columns", [])
    
    matched = None
    for row in sec_rows:
        d = dict(zip(sec_cols, row))
        if d.get("isin") == isin:
            matched = d
            break
            
    if matched:
        print(f"   Найдено: secid={matched['secid']}, shortname={matched.get('shortname')}")
        secid = matched["secid"]
        
        print(f"\n2. Запрос рыночных данных для secid={secid} на доске TQOB...")
        url2 = f"https://iss.moex.com/iss/engines/stock/markets/bonds/boards/TQOB/securities/{secid}.json?iss.meta=off"
        req2 = urllib.request.Request(url2, headers={"User-Agent": "romul-market/1.0"})
        with urllib.request.urlopen(req2, timeout=10, context=_CTX) as r:
            data2 = json.loads(r.read().decode("utf-8"))
            
        print("   Ключи в ответе:", list(data2.keys()))
        if "securities" in data2 and data2["securities"].get("data"):
            sec_data = dict(zip(data2["securities"].get("columns", []), data2["securities"].get("data", [[]])[0]))
            print("   Поля securities:", {k: v for k, v in sec_data.items() if k in ["COUPONPERCENT", "MATDATE", "PREVPRICE", "NAME"]})
        if "marketdata" in data2 and data2["marketdata"].get("data"):
            md_data = dict(zip(data2["marketdata"].get("columns", []), data2["marketdata"].get("data", [[]])[0]))
            print("   Поля marketdata:", {k: v for k, v in md_data.items() if k in ["LAST", "WAPRICE", "YIELD"]})
        else:
            print("   ⚠️ marketdata пустой! Возможно, бумага не торгуется на TQOB.")
    else:
        print("   ❌ ISIN не найден в списке exchange_bond")
except Exception as e:
    print(f"   ❌ Ошибка: {e}")
