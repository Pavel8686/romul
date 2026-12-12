"""MacroOracle — оракул для макроэкономики.





1) check_identities: бухгалтерские тождества (жёсткая истина).





2) SPECS + generate_task/verify: числовые задачи с известным ответом.





"""





import json





import random





import re











TOL_ABS = 1e-4





TOL_REL = 1e-4

















def _close(a, b):





    if a is None or b is None:





        return False





    return abs(a - b) <= max(TOL_ABS, TOL_REL * max(abs(a), abs(b)))

















def check_identities(d):





    """d: dict макропоказателей. Возвращает список нарушений."""





    v = []











    def has(*keys):





        return all(k in d and d[k] is not None for k in keys)











    if has("Y", "C", "I", "G", "X", "M"):





        e = d["C"] + d["I"] + d["G"] + (d["X"] - d["M"])





        if not _close(d["Y"], e):





            v.append(("gdp_expenditure", d["Y"], e))





    if has("NX", "X", "M"):





        e = d["X"] - d["M"]





        if not _close(d["NX"], e):





            v.append(("net_exports", d["NX"], e))





    if has("Yd", "Y", "T", "TR"):





        e = d["Y"] - d["T"] + d["TR"]





        if not _close(d["Yd"], e):





            v.append(("disposable_income", d["Yd"], e))





    if has("S", "Yd", "C"):





        e = d["Yd"] - d["C"]





        if not _close(d["S"], e):





            v.append(("private_saving", d["S"], e))





    if has("S", "I", "T", "G", "NX"):





        tr = d.get("TR") or 0.0





        e = (d["S"] - d["I"]) + (d["T"] - tr - d["G"])





        if not _close(d["NX"], e):





            v.append(("sectoral_balances", d["NX"], e))





    if has("LF", "E", "U"):





        e = d["E"] + d["U"]





        if not _close(d["LF"], e):





            v.append(("labor_force", d["LF"], e))





    if has("u", "U", "LF") and d["LF"]:





        e = d["U"] / d["LF"] * 100.0





        if not _close(d["u"], e):





            v.append(("unemployment_rate", d["u"], e))





    if has("deficit", "G", "T"):





        tr = d.get("TR") or 0.0





        e = d["G"] + tr - d["T"]





        if not _close(d["deficit"], e):





            v.append(("budget_deficit", d["deficit"], e))





    if has("real", "nominal", "deflator") and d["deflator"]:





        e = d["nominal"] / d["deflator"] * 100.0





        if not _close(d["real"], e):





            v.append(("real_gdp", d["real"], e))





    if has("M2", "MB", "m") and d["MB"]:





        e = d["m"] * d["MB"]





        if not _close(d["M2"], e):





            v.append(("money_multiplier", d["M2"], e))





    return v

















SPECS = {}











SPECS["gdp_expenditure"] = {





    "gen": lambda r: {"C": r.randint(40, 90), "I": r.randint(10, 30),





                      "G": r.randint(10, 30), "X": r.randint(5, 25),





                      "M": r.randint(5, 25)},





    "q": ("Расходы (трлн): C={C}, I={I}, G={G}, X={X}, M={M}. "





          "Вычисли ВВП: Y = C + I + G + (X - M). Ответ - одно число."),





    "ans": lambda p: p["C"] + p["I"] + p["G"] + (p["X"] - p["M"]),





}











SPECS["net_exports"] = {





    "gen": lambda r: {"X": r.randint(10, 40), "M": r.randint(10, 40)},





    "q": "Экспорт X={X}, импорт M={M}. Найди NX = X - M. Ответ - одно число.",





    "ans": lambda p: p["X"] - p["M"],





}











SPECS["real_gdp"] = {





    "gen": lambda r: {"nom": r.randint(100, 300), "df": r.randint(90, 130)},





    "q": ("Номинальный ВВП={nom}, дефлятор={df} (%). "





          "Найди реальный ВВП = nom / df * 100. Ответ - одно число."),





    "ans": lambda p: p["nom"] / p["df"] * 100.0,





}











SPECS["gdp_deflator"] = {





    "gen": lambda r: {"real": r.randint(100, 300),





                      "nom": r.randint(110, 340)},





    "q": ("Номинальный ВВП={nom}, реальный={real}. "





          "Найди дефлятор (%) = nom / real * 100. Ответ - одно число."),





    "ans": lambda p: p["nom"] / p["real"] * 100.0,





}











SPECS["unemployment_rate"] = {





    "gen": lambda r: {"E": r.randint(50, 100), "U": r.randint(1, 20)},





    "q": ("Занятые E={E}, безработные U={U} (млн). "





          "Найди уровень безработицы (%) = U / (E + U) * 100. "





          "Ответ - одно число."),





    "ans": lambda p: p["U"] / (p["E"] + p["U"]) * 100.0,





}











SPECS["lfpr"] = {





    "gen": lambda r: {"WAP": r.randint(60, 100), "LF": r.randint(30, 60)},





    "q": ("Рабочая сила LF={LF}, население труд. возраста WAP={WAP}. "





          "Найди уровень участия (%) = LF / WAP * 100. Ответ - одно число."),





    "ans": lambda p: p["LF"] / p["WAP"] * 100.0,





}











SPECS["inflation"] = {





    "gen": lambda r: {"p0": r.randint(100, 200),





                      "d": r.randint(1, 15)},





    "post": lambda p: dict(p, p1=p["p0"] + p["d"]),





    "q": ("ИПЦ прошлый={p0}, текущий={p1}. "





          "Найди инфляцию (%) = (p1 - p0) / p0 * 100. Ответ - одно число."),





    "ans": lambda p: (p["p1"] - p["p0"]) / p["p0"] * 100.0,





}











SPECS["disposable_income"] = {





    "gen": lambda r: {"Y": r.randint(100, 200), "T": r.randint(10, 40),





                      "TR": r.randint(5, 20)},





    "q": ("Доход Y={Y}, налоги T={T}, трансферты TR={TR}. "





          "Найди располагаемый доход Yd = Y - T + TR. Ответ - одно число."),





    "ans": lambda p: p["Y"] - p["T"] + p["TR"],





}











SPECS["private_saving"] = {





    "gen": lambda r: {"Yd": r.randint(90, 180), "C": r.randint(50, 85)},





    "q": ("Располагаемый доход Yd={Yd}, потребление C={C}. "





          "Найди сбережения S = Yd - C. Ответ - одно число."),





    "ans": lambda p: p["Yd"] - p["C"],





}











SPECS["sectoral_nx"] = {





    "gen": lambda r: {"S": r.randint(20, 40), "I": r.randint(15, 35),





                      "T": r.randint(15, 35), "G": r.randint(20, 40)},





    "q": ("S={S}, I={I}, T={T}, G={G}. Из тождества секторальных балансов "





          "найди NX = (S - I) + (T - G), где T - чистые налоги "





          "(уже за вычетом трансфертов). Ответ - одно число."),





    "ans": lambda p: (p["S"] - p["I"]) + (p["T"] - p["G"]),





}











SPECS["money_multiplier"] = {





    "gen": lambda r: {"MB": r.randint(10, 50),





                      "m": round(r.uniform(2.0, 6.0), 2)},





    "q": ("Денежная база MB={MB}, широкая масса M2={M2}. "





          "Найди мультипликатор m = M2 / MB. Ответ - одно число."),





    "ans": lambda p: p["M2"] / p["MB"],





    "post": lambda p: dict(p, M2=round(p["m"] * p["MB"], 4)),





}











SPECS["fisher_real_rate"] = {





    "gen": lambda r: {"i": r.randint(5, 20), "pi": r.randint(1, 10)},





    "q": ("Номинальная ставка i={i}%, инфляция pi={pi}%. "





          "Найди реальную ставку по Фишеру r = i - pi. Ответ - одно число."),





    "ans": lambda p: p["i"] - p["pi"],





}











SPECS["budget_deficit"] = {





    "gen": lambda r: {"G": r.randint(20, 50), "T": r.randint(15, 45)},





    "q": ("Расходы бюджета G={G}, доходы T={T}. "





          "Найди дефицит = G - T. Ответ - одно число."),





    "ans": lambda p: p["G"] - p["T"],





}











SPECS["quantity_velocity"] = {





    "gen": lambda r: {"M": r.randint(50, 150), "P": r.randint(90, 130),





                      "Y": r.randint(100, 300)},





    "q": ("M={M}, индекс цен P={P} (база=100), реальный выпуск Y={Y}. "





          "Из M*V = (P/100)*Y найди V = P*Y/(100*M). Ответ - одно число."),





    "ans": lambda p: p["P"] * p["Y"] / (100.0 * p["M"]),





}



















SPECS["formula_gdp_expenditure"] = {

    "alias": r"formula_gdp|formula.*gdp|формула.*ввп.*расходам",

    "question": "Напиши функцию с именем gdp_expenditure(C, I, G, X, M), которая возвращает ВВП по расходам: Y = C + I + G + (X - M).",

    "test_code": """

def test_gdp_formula():




    assert gdp_expenditure(100, 20, 15, 10, 5) == 140

    assert gdp_expenditure(50, 10, 10, 5, 15) == 60

""",

    "check": lambda code: "def gdp_expenditure" in code and "C + I + G" in code,

}



SPECS["formula_quantity_velocity"] = {

    "alias": r"formula_velocity|formula.*velocity|формула.*скорость.*денег",

    "question": "Напиши функцию с именем quantity_velocity(M, P, Y), которая возвращает скорость обращения денег: V = (P/100) * Y / M.",

    "test_code": """

def test_velocity_formula():




    v = quantity_velocity(100, 120, 200)

    assert abs(v - 2.4) < 1e-6

""",

    "check": lambda code: "def quantity_velocity" in code and "P" in code and "Y" in code,

}






SPECS["formula_gdp_deflator"] = {
    "alias": r"formula_gdp_deflator|formula.*deflator|формула.*дефлятор",
    "question": "Напиши функцию с именем gdp_deflator(nom, real), которая возвращает дефлятор ВВП (%): (nom / real) * 100.",
    "test_code": """
def test_gdp_deflator():
    assert abs(gdp_deflator(207, 131) - 158.015267) < 1e-4
    assert abs(gdp_deflator(100, 100) - 100.0) < 1e-4
""",
    "check": lambda code: "def gdp_deflator" in code and "nom" in code and "real" in code,
}

SPECS["formula_sectoral_nx"] = {
    "alias": r"formula_sectoral_nx|formula.*nx|формула.*чистый.*экспорт",
    "question": "Напиши функцию с именем sectoral_nx(S, I, T, G), которая возвращает чистый экспорт (NX) из тождества секторальных балансов: NX = (S - I) + (T - G).",
    "test_code": """
def test_sectoral_nx():
    assert sectoral_nx(38, 20, 16, 23) == 11
    assert sectoral_nx(100, 50, 40, 60) == 30
""",
    "check": lambda code: "def sectoral_nx" in code,
}

class MacroOracle:





    MARKER = "[MACRO_TASK]"











    def kinds(self):





        return list(SPECS.keys())











    def generate_task(self, kind=None, seed=None):





        r = random.Random(seed)





        if kind and kind.startswith('formula_'):

            spec = SPECS[kind]

            question = spec.get('question', '')

            payload = {'kind': kind, 'type': 'formula'}

            text = question + '\n' + self.MARKER + json.dumps(payload, ensure_ascii=False)

            return {'kind': kind, 'question': question, 'answer': 'formula',

                    'params': {}, 'text': text}

    

        kind = kind or r.choice(self.kinds())





        spec = SPECS[kind]





        p = spec["gen"](r)





        if "post" in spec:





            p = spec["post"](p)





        q = spec["q"].format(**p)





        ans = float(spec["ans"](p))





        payload = {"kind": kind, "params": p, "answer": round(ans, 6)}





        text = q + "\n" + self.MARKER + json.dumps(payload, ensure_ascii=False)





        return {"kind": kind, "question": q, "answer": ans,





                "params": p, "text": text}











    def parse_task(self, text):





        if not text or self.MARKER not in text:





            return None





        raw = text.split(self.MARKER, 1)[1].strip()





        try:





            return json.loads(raw.splitlines()[0])





        except Exception:





            return None











    @staticmethod





    def extract_number(response):





        if response is None:





            return None





        s = str(response).replace(chr(160), " ").replace(chr(8239), " ")





        s = s.replace(",", ".")





        m = re.search(r"ОТВЕТ\s*:\s*(-?\d[\d ]*(?:\.\d+)?)", s, re.I)





        if m:





            return float(m.group(1).replace(" ", ""))





        def _norm(mm):





            return mm.group(0).replace(" ", "")





        s = re.sub(r"(?<!\d)\d{1,3}(?: \d{3})+(?!\d)", _norm, s)





        nums = re.findall(r"-?\d+(?:\.\d+)?", s)





        if not nums:





            return None





        return float(nums[-1])











    def verify(self, task, response):





        got = self.extract_number(response)





        exp = float(task.get("answer"))





        if got is None:





            return {"pass": False, "expected": exp, "got": None,





                    "reason": "нет числа в ответе"}





        ok = _close(got, exp)





        return {"pass": ok, "expected": exp, "got": got,





                "reason": "ok" if ok else "ожидалось %.6f, получено %.6f" % (exp, got)}





