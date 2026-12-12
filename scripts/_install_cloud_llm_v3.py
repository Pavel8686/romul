from pathlib import Path
import re

TARGET = Path(r"G:\Romul\scripts\llm_instruct.py")
text = TARGET.read_text(encoding="utf-8")

# 1. Cloud-блок после импортов
if "ROMUL_USE_CLOUD" not in text:
    m = re.search(r"^((?:import [^\n]+\n|from [^\n]+\n)+)", text, re.MULTILINE)
    if not m:
        print("[FAIL] нет блока импортов")
        raise SystemExit(1)
    cloud_block = '''
import os as _os
_USE_CLOUD = _os.getenv("ROMUL_USE_CLOUD", "0") == "1"
_CLOUD_URL = _os.getenv("ROMUL_CLOUD_URL", "http://localhost:11434/v1")
_CLOUD_KEY = _os.getenv("ROMUL_CLOUD_KEY", "ollama")
_CLOUD_MODEL = _os.getenv("ROMUL_CLOUD_MODEL", "qwen2.5-coder:32b")
_CLOUD_CLIENT = None

def _get_cloud_client():
    global _CLOUD_CLIENT
    if _CLOUD_CLIENT is None:
        from openai import OpenAI
        _CLOUD_CLIENT = OpenAI(base_url=_CLOUD_URL, api_key=_CLOUD_KEY)
    return _CLOUD_CLIENT

def _cloud_generate(prompt, max_tokens=500, temperature=0.0, stop=None):
    kwargs = {
        "model": _CLOUD_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    if stop:
        kwargs["stop"] = stop if isinstance(stop, list) else [stop]
    client = _get_cloud_client()
    resp = client.chat.completions.create(**kwargs)
    return resp.choices[0].message.content or ""
'''
    text = text[:m.end()] + cloud_block + text[m.end():]
    print("OK: cloud-блок добавлен")

# 2. В generate() — первая строка: если USE_CLOUD — в облако
m2 = re.search(r"^(def generate\(prompt[^)]*\)[^:]*:\n)", text, re.MULTILINE)
if m2:
    insert = (
        '    if _USE_CLOUD:\n'
        '        return _cloud_generate(prompt, max_tokens=max_tokens,\n'
        '                               temperature=temperature, stop=stop)\n'
    )
    # защита от дублирования
    after = text[m2.end():m2.end()+300]
    if "_cloud_generate(prompt" not in after:
        text = text[:m2.end()] + insert + text[m2.end():]
        print("OK: generate() патчен")
    else:
        print("SKIP: generate() уже патчен")

TARGET.write_text(text, encoding="utf-8")
import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")