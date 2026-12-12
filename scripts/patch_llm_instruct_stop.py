"""V4.2b: llm_instruct.generate — добавить параметр stop (для stop-tokens).
Идемпотентно. Бэкап: scripts/llm_instruct.py.bak.v42b
"""
import shutil
from pathlib import Path

LI = Path("scripts/llm_instruct.py")
BAK = Path("scripts/llm_instruct.py.bak.v42b")

OLD = '''def generate(prompt, max_tokens=256, temperature=0.7, top_p=0.9):
    """Прямая генерация: prompt -> текст."""
    llm = _load()
    out = llm.create_chat_completion(
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens,
        temperature=temperature,
        top_p=top_p,
    )
    return out["choices"][0]["message"]["content"]
'''

NEW = '''def generate(prompt, max_tokens=256, temperature=0.7, top_p=0.9, stop=None):
    """Прямая генерация: prompt -> текст. V4.2b: +stop (список строк)."""
    llm = _load()
    kwargs = dict(
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens,
        temperature=temperature,
        top_p=top_p,
    )
    if stop:
        kwargs["stop"] = stop
    out = llm.create_chat_completion(**kwargs)
    return out["choices"][0]["message"]["content"]
'''


def main():
    if not LI.exists():
        print(f"FAIL: {LI} не найден")
        return 1
    src = LI.read_text(encoding="utf-8")
    if "V4.2b: +stop" in src:
        print("OK: V4.2b уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл 'def generate(prompt, max_tokens=256...)'")
        print("Пришли: Get-Content .\\scripts\\llm_instruct.py | Select-Object -Skip 30 -First 20")
        return 2
    if not BAK.exists():
        shutil.copy2(LI, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    LI.write_text(src, encoding="utf-8")
    print(f"OK: {LI} обновлён (generate + stop)")
    print("Проверка: python -m py_compile .\\scripts\\llm_instruct.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())