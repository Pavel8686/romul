from pathlib import Path

P = Path("scripts/code_generator.py")
src = P.read_text(encoding="utf-8")

# Вставить перед закрывающей } словаря TEMPLATES
# Ищем "    # Факториал\n" — вставим после блока факториала, но перед }
MARKER = '    "factorial": '

if '"проверки знака"' in src or '"знак"' in src:
    print("ALREADY has sign template")
    raise SystemExit(0)

if MARKER not in src:
    print("NOT FOUND factorial marker")
    raise SystemExit(1)

# Найдём конец строки с "factorial" и вставим после неё
idx = src.find(MARKER)
# конец строки
eol = src.find("\n", idx)
insert_pos = eol + 1

BLOCK = (
    '    # v3.32-fix: проверка знака числа\n'
    '    "проверки знака": \'def check_sign(x):\\n    """Проверка знака числа."""\\n    if x > 0:\\n        return "positive"\\n    elif x < 0:\\n        return "negative"\\n    else:\\n        return "zero"\\n\',\n'
    '    "проверка знака": \'def check_sign(x):\\n    """Проверка знака числа."""\\n    if x > 0:\\n        return "positive"\\n    elif x < 0:\\n        return "negative"\\n    else:\\n        return "zero"\\n\',\n'
    '    "знак": \'def check_sign(x):\\n    """Проверка знака числа."""\\n    if x > 0:\\n        return "positive"\\n    elif x < 0:\\n        return "negative"\\n    else:\\n        return "zero"\\n\',\n'
    '    "sign": \'def check_sign(x):\\n    """Проверка знака числа."""\\n    if x > 0:\\n        return "positive"\\n    elif x < 0:\\n        return "negative"\\n    else:\\n        return "zero"\\n\',\n'
)

src = src[:insert_pos] + BLOCK + src[insert_pos:]
P.write_text(src, encoding="utf-8")
print("SIGN TEMPLATE INSERTED")
