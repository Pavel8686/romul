# G:\Romul\scripts\_patch_testgen_gen_syn.py
"""Патч TestGenerator.generate: fallback по description (DESCRIPTION_SYNONYMS)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "test_generator.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4204gen"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

OLD = '''    def generate(self, code: str, description: str = "") -> str:
        if not code or not code.strip():
            return ""
        for pattern, test_template in TEMPLATES:
            m = re.search(pattern, code)
            if m:
                fn = m.group("fn")
                return test_template.format(fn=fn).strip()
        # Без шаблона — не генерируем тест (pytest пропустит, Romul отдаст verified)
        return ""'''

NEW = '''    def generate(self, code: str, description: str = "") -> str:
        if not code or not code.strip():
            return ""
        # Шаг 1: по code (regex)
        for pattern, test_template in TEMPLATES:
            m = re.search(pattern, code)
            if m:
                fn = m.group("fn")
                return test_template.format(fn=fn).strip()
        # Шаг 2 (V4.20.4): по description через DESCRIPTION_SYNONYMS
        real_fn = None
        m_real = re.search(r"def\\s+(\\w+)", code)
        if m_real:
            real_fn = m_real.group(1)
        if description and "DESCRIPTION_SYNONYMS" in globals():
            for desc_pat, name_pat in DESCRIPTION_SYNONYMS:
                if re.search(desc_pat, description, re.IGNORECASE):
                    fake_name = name_pat.split("|")[0].lstrip("(?:")
                    fake_code = f"def {fake_name}(x): pass"
                    for pattern, test_template in TEMPLATES:
                        m2 = re.search(pattern, fake_code)
                        if m2:
                            fn = real_fn or fake_name
                            return test_template.format(fn=fn).strip()
        # Без шаблона — пустая строка
        return ""'''

if OLD not in text:
    print("НЕТ СОВПАДЕНИЙ — показать текущий generate:")
    import re
    m = re.search(r"def generate\(.*?(?=\n\n\n|\nif __name__)", text, re.DOTALL)
    if m:
        print(repr(m.group(0)[:600]))
    sys.exit(1)

text = text.replace(OLD, NEW, 1)

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: generate — fallback по description")