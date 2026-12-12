import sys
sys.path.insert(0, '.')
from scripts.self_reflection import SelfReflection

sr = SelfReflection()

tests = [
    ("Что такое RSI?", "RSI — индекс относительной силы, показывает перекупленность или перепроданность актива. Рассчитывается на основе средних изменений цены за 14 дней.", 0.745, ["book_ta_v1"]),
    ("Что такое RSI?", "Не знаю.", 0.0, []),
    ("Что такое RSI?", "ксвокнабжем 6 3,081422 мяинеледзардопуджемимаметсисимынжеталпимиксвокнабиртун", 0.2, []),
]

for q, a, conf, src in tests:
    print(f"\n{'='*60}\nanswer: {a[:60]}...\n{'='*60}")
    r = sr.reflect(q, a, confidence=conf, sources=src)
    print(f"relevance:    {r['relevance']['overall']}")
    print(f"completeness: {r['completeness']['overall']}")
    print(f"accuracy:     {r['accuracy']['overall']}")
    print(f"style:        {r['style']['overall']}")
    print(f"quality:      {r['quality_score']}")
