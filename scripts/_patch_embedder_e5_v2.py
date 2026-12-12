from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\embedder.py")
text = TARGET.read_text(encoding="utf-8")

if "_is_e5" in text:
    print("SKIP: e5-патч уже есть")
    raise SystemExit(0)

# 1. В __init__ — self._is_e5
OLD_INIT = '        self.model_name = MODELS.get(model_key, MODELS[DEFAULT_MODEL])\n'
NEW_INIT = (
    '        self.model_name = MODELS.get(model_key, MODELS[DEFAULT_MODEL])\n'
    '        self._is_e5 = "e5" in self.model_name.lower()\n'
)
if OLD_INIT not in text:
    print("[FAIL] не нашёл self.model_name = ...")
    raise SystemExit(1)
text = text.replace(OLD_INIT, NEW_INIT, 1)
print("OK: self._is_e5 добавлен")

# 2. embed(text) — query-префикс
OLD_EMBED = '''        self.stats_data["cache_misses"] += 1
        vec = self.model.encode([text])[0].tolist()
        self._put_in_cache(text, vec)
        self.stats_data["time_total"] += time.time() - start
        return vec
'''
NEW_EMBED = '''        self.stats_data["cache_misses"] += 1
        encode_text = ("query: " + text) if self._is_e5 else text
        vec = self.model.encode([encode_text])[0].tolist()
        self._put_in_cache(text, vec)
        self.stats_data["time_total"] += time.time() - start
        return vec
'''
if OLD_EMBED not in text:
    print("[FAIL] не нашёл embed body")
    raise SystemExit(1)
text = text.replace(OLD_EMBED, NEW_EMBED, 1)
print("OK: embed → query-префикс")

# 3. embed_batch — passage-префикс (индексация)
OLD_BATCH = '''            vecs = self.model.encode(batch, show_progress_bar=False).tolist()
            computed.extend(vecs)
'''
NEW_BATCH = '''            encode_batch = (
                ["passage: " + t for t in batch] if self._is_e5 else batch
            )
            vecs = self.model.encode(encode_batch, show_progress_bar=False).tolist()
            computed.extend(vecs)
'''
if OLD_BATCH not in text:
    print("[FAIL] не нашёл embed_batch body")
    raise SystemExit(1)
text = text.replace(OLD_BATCH, NEW_BATCH, 1)
print("OK: embed_batch → passage-префикс")

TARGET.write_text(text, encoding="utf-8")
import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")