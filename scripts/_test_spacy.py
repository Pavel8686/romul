import spacy
import time

t = time.time()
nlp = spacy.load("ru_core_news_sm")
print(f"model loaded: {time.time()-t:.1f}s")

text = "ЦБ РФ повысил ключевую ставку до 7.5%. Инфляция в России составила 6.5%. Курс USD/RUB вырос на 2%."
t = time.time()
doc = nlp(text)
print(f"parsed: {time.time()-t:.2f}s")
print("entities:")
for ent in doc.ents:
    print(f"  {ent.text!r:30s} {ent.label_}")
print("tokens (PROPN/NOUN):")
for token in doc:
    if token.pos_ in ("PROPN", "NOUN") and len(token.text) > 3:
        print(f"  {token.text!r:30s} {token.pos_}")
