"""
syntax_fixer.py
V3.16.1 — SyntaxFixer. Контейнер coding.

Точное исправление синтаксических ошибок (скобки, кавычки).
"""

import ast
import re


class SyntaxFixer:
    """Исправляет синтаксические ошибки."""

    PAIRS = {"(": ")", "[": "]", "{": "}"}
    REVERSE_PAIRS = {")": "(", "]": "[", "}": "{"}

    def fix(self, code):
        """Исправляет синтаксис."""
        changes = []
        fixed = code

        # 1. Проверяем, есть ли ошибка
        try:
            ast.parse(fixed)
            return {"success": True, "fixed_code": fixed, "changes": []}
        except SyntaxError as e:
            error_msg = str(e)

        # 2. Кавычки (если нужно)
        if "unterminated string" in error_msg:
            fixed, quote_changes = self._fix_quotes(fixed)
            changes.extend(quote_changes)

        # 3. Скобки (всегда)
        try:
            ast.parse(fixed)
        except SyntaxError:
            fixed, stack_changes = self._fix_brackets(fixed)
            changes.extend(stack_changes)

        # 4. Проверяем результат
        try:
            ast.parse(fixed)
            return {"success": True, "fixed_code": fixed, "changes": changes}
        except SyntaxError as e:
            return {
                "success": False,
                "fixed_code": fixed,
                "changes": changes,
                "error": str(e),
            }

    # =========================================================
    # Скобки
    # =========================================================

    def _fix_brackets(self, code):
        """Исправляет незакрытые скобки."""
        changes = []
        lines = code.split("\n")
        new_lines = []

        for line_idx, line in enumerate(lines):
            in_string = False
            quote_char = None
            new_line = ""
            stack = []
            i = 0

            while i < len(line):
                ch = line[i]

                # Строки
                if in_string:
                    new_line += ch
                    if ch == quote_char and (i == 0 or line[i-1] != "\\"):
                        in_string = False
                    i += 1
                    continue

                if ch in ('"', "'"):
                    in_string = True
                    quote_char = ch
                    new_line += ch
                    i += 1
                    continue

                # Скобки
                if ch in self.PAIRS:
                    stack.append(ch)
                    new_line += ch
                elif ch in self.REVERSE_PAIRS:
                    if stack:
                        open_ch = stack.pop()
                        if self.PAIRS.get(open_ch) == ch:
                            new_line += ch
                        else:
                            correct = self.PAIRS.get(open_ch, ch)
                            new_line += correct
                            changes.append(f"Line {line_idx+1}: '{ch}' -> '{correct}'")
                    else:
                        # Лишняя — пропускаем
                        changes.append(f"Line {line_idx+1}: лишняя '{ch}' удалена")
                else:
                    new_line += ch

                i += 1

            # Закрываем оставшиеся скобки
            if stack:
                closing = "".join(self.PAIRS[ch] for ch in reversed(stack))
                # Для def/class — перед :
                if (new_line.strip().startswith("def ") or new_line.strip().startswith("class ")) and ":" in new_line:
                    colon_pos = new_line.rfind(":")
                    new_line = new_line[:colon_pos] + closing + new_line[colon_pos:]
                else:
                    new_line += closing
                changes.append(f"Line {line_idx+1}: добавлены '{closing}'")

            new_lines.append(new_line)

        return "\n".join(new_lines), changes

    # =========================================================
    # Кавычки
    # =========================================================

    def _fix_quotes(self, code):
        """Исправляет незакрытые кавычки."""
        changes = []
        for quote in ('"', "'"):
            clean = re.sub(r"\\" + quote, "", code)
            if clean.count(quote) % 2 != 0:
                code += quote
                changes.append(f"Добавлена закрывающая кавычка '{quote}'")
        return code, changes


if __name__ == "__main__":
    print("=" * 60)
    print("Тест SyntaxFixer")
    print("=" * 60)

    fixer = SyntaxFixer()

    tests = [
        ("def add(a, b:\n    return a + b", "Незакрытая ("),
        ("def add(a, b):\n    return a + b)", "Лишняя )"),
        ("x = [1, 2, 3", "Незакрытая ["),
        ('print("hello', "Незакрытая кавычка"),
        ("def add(a, b):\n    return a + b", "Уже правильно"),
    ]

    for code, desc in tests:
        print(f"\n--- {desc} ---")
        print(f"  Код: {code!r}")
        result = fixer.fix(code)
        print(f"  Success: {result['success']}")
        print(f"  Исправлено: {result['fixed_code']!r}")
        if result.get("changes"):
            for c in result["changes"]:
                print(f"    - {c}")
        if result.get("error"):
            print(f"  Ошибка: {result['error']}")