from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\reindex_e5base.py")
text = TARGET.read_text(encoding="utf-8")

if "disable_progress_bar" in text:
    print("SKIP: уже патчен")
    raise SystemExit(0)

# Вставить отключение прогресс-бара ПЕРЕД импортом sentence_transformers
OLD_IMPORT = "from sentence_transformers import SentenceTransformer"
NEW_IMPORT = '''import os
os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

from transformers.utils import logging as _tf_logging
_tf_logging.disable_progress_bar()
_tf_logging.set_verbosity_error()

from sentence_transformers import SentenceTransformer'''

if OLD_IMPORT not in text:
    print("[FAIL] не нашёл импорт SentenceTransformer")
    raise SystemExit(1)

text = text.replace(OLD_IMPORT, NEW_IMPORT, 1)
TARGET.write_text(text, encoding="utf-8")
print("OK: прогресс-бар отключён")
import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")