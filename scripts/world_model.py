"""World Model — «если X, то Y».

Rule-based: 5 правил для finance и coding.
Проверка: если гипотеза противоречит правилу — отбросить.
"""
import json
from pathlib import Path


DEFAULT_RULES = {
    "finance": [
        {"if": "ставка цб растёт", "then": "инфляция снижается"},
        {"if": "ставка цб растёт", "then": "курс рубля укрепляется"},
        {"if": "инфляция растёт", "then": "ставка цб растёт"},
        {"if": "нефть растёт", "then": "курс рубля укрепляется"},
        {"if": "ставка цб снижается", "then": "кредиты дешевеют"},
    ],
    "coding": [
        {"if": "re.match", "then": "нужен import re"},
        {"if": "len(arr) - 1", "then": "индекс последнего элемента"},
        {"if": "def f(a, b=0)", "then": "b — параметр по умолчанию"},
        {"if": "try:", "then": "нужен except"},
        {"if": "with open(", "then": "файл закроется автоматически"},
    ],
}


class WorldModel:
    def __init__(self, path="data/world_model.json"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            try:
                self.rules = json.loads(self.path.read_text(encoding="utf-8"))
            except Exception:
                self.rules = dict(DEFAULT_RULES)
        else:
            self.rules = dict(DEFAULT_RULES)
            self._save()

    def _save(self):
        self.path.write_text(
            json.dumps(self.rules, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def predict(self, statement, category="general"):
        rules = self.rules.get(category, [])
        s = statement.lower()
        contradictions = []
        for r in rules:
            if r["if"] in s and r["then"] not in s:
                # Простая эвристика: если «если» есть, а «то» нет — не противоречие.
                # Противоречие — если есть A и явно НЕ-B. Пока не реализуем.
                pass
        return {"consistent": len(contradictions) == 0,
                "contradictions": contradictions}

    def add_rule(self, if_part, then_part, category="general"):
        self.rules.setdefault(category, []).append({
            "if": if_part.lower(), "then": then_part.lower()
        })
        self._save()

    def stats(self):
        return {cat: len(rules) for cat, rules in self.rules.items()}


if __name__ == "__main__":
    wm = WorldModel()
    print("Stats:", wm.stats())
    print("Predict:", wm.predict("ставка цб растёт, инфляция снижается", "finance"))