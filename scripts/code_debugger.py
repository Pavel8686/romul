"""
code_debugger.py
B22 — Debugger + Refactorer. Контейнер coding. Версия Romul v2.7.

Запуск кода в sandbox, анализ ошибок, рефакторинг.
"""

import sys
import ast
import traceback
import io
import contextlib
from pathlib import Path
from datetime import datetime


class CodeDebugger:
    """Отладчик Python-кода."""

    def __init__(self):
        self.timeout = 5  # секунд

    # =========================================================
    # Запуск в sandbox
    # =========================================================

    def run_sandbox(self, code, timeout=5):
        """Запускает код в ограниченном окружении."""
        # Проверка синтаксиса
        try:
            ast.parse(code)
        except SyntaxError as e:
            return {
                "success": False,
                "error_type": "SyntaxError",
                "error": str(e),
                "line": e.lineno,
                "traceback": None,
            }

        # Ограниченные builtins
        safe_builtins = {
            "print": print,
            "len": len,
            "range": range,
            "int": int,
            "float": float,
            "str": str,
            "list": list,
            "dict": dict,
            "set": set,
            "tuple": tuple,
            "bool": bool,
            "sum": sum,
            "min": min,
            "max": max,
            "abs": abs,
            "round": round,
            "enumerate": enumerate,
            "zip": zip,
            "sorted": sorted,
            "reversed": reversed,
            "any": any,
            "all": all,
            "isinstance": isinstance,
        }

        # Перехватываем stdout
        output = io.StringIO()

        try:
            with contextlib.redirect_stdout(output):
                exec(code, {"__builtins__": safe_builtins}, {})
            return {
                "success": True,
                "output": output.getvalue(),
                "error": None,
                "error_type": None,
                "traceback": None,
            }
        except Exception as e:
            tb = traceback.format_exc()
            return {
                "success": False,
                "output": output.getvalue(),
                "error": str(e),
                "error_type": type(e).__name__,
                "traceback": tb,
            }

    # =========================================================
    # Анализ ошибок
    # =========================================================

    def analyze_error(self, error_result):
        """Анализирует ошибку и предлагает исправление."""
        if error_result.get("success"):
            return {"has_error": False}

        error_type = error_result.get("error_type", "Unknown")
        error_msg = error_result.get("error", "")

        suggestions = []

        if error_type == "SyntaxError":
            suggestions.append("Проверьте скобки, кавычки, двоеточия")
            if "unexpected EOF" in error_msg:
                suggestions.append("Возможно, не закрыта скобка или кавычка")
        elif error_type == "NameError":
            suggestions.append("Переменная не определена. Проверьте имя.")
            # Извлекаем имя
            import re
            match = re.search(r"name '(\w+)' is not defined", error_msg)
            if match:
                suggestions.append(f"Определите переменную '{match.group(1)}' перед использованием")
        elif error_type == "TypeError":
            suggestions.append("Неверный тип аргумента. Проверьте типы.")
        elif error_type == "ZeroDivisionError":
            suggestions.append("Деление на ноль. Проверьте делитель.")
        elif error_type == "IndexError":
            suggestions.append("Индекс вне диапазона. Проверьте длину списка.")
        elif error_type == "KeyError":
            suggestions.append("Ключ не найден в словаре. Проверьте ключи.")
        elif error_type == "IndentationError":
            suggestions.append("Проверьте отступы (4 пробела на уровень).")
        else:
            suggestions.append("Неизвестная ошибка. Проверьте логику.")

        return {
            "has_error": True,
            "error_type": error_type,
            "error": error_msg,
            "suggestions": suggestions,
        }


class CodeRefactorer:
    """Рефакторинг Python-кода."""

    # =========================================================
    # Форматирование
    # =========================================================

    def format_code(self, code):
        """Форматирует код через black."""
        try:
            import black
            mode = black.Mode()
            formatted = black.format_str(code, mode=mode)
            return {
                "success": True,
                "formatted": formatted,
                "changed": formatted != code,
            }
        except ImportError:
            return {"success": False, "error": "black не установлен"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def sort_imports(self, code):
        """Сортирует импорты через isort."""
        try:
            import isort
            sorted_code = isort.code(code)
            return {
                "success": True,
                "sorted": sorted_code,
                "changed": sorted_code != code,
            }
        except ImportError:
            return {"success": False, "error": "isort не установлен"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # =========================================================
    # Простые улучшения
    # =========================================================

    def simple_improvements(self, code):
        """Простые улучшения кода."""
        improvements = []
        new_code = code

        # Убираем trailing whitespace
        new_code = "\n".join(line.rstrip() for line in new_code.split("\n"))
        if new_code != code:
            improvements.append("Убраны пробелы в конце строк")

        # Проверяем наличие docstring у функций
        try:
            tree = ast.parse(new_code)
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    if not ast.get_docstring(node):
                        improvements.append(f"Функция '{node.name}' без docstring")
        except SyntaxError:
            pass

        return {
            "code": new_code,
            "improvements": improvements,
            "changed": new_code != code,
        }

    # =========================================================
    # Полный рефакторинг
    # =========================================================

    def full_refactor(self, code):
        """Полный рефакторинг: sort_imports → format → simple."""
        result = {"original": code}
        current = code

        # 1. isort
        r1 = self.sort_imports(current)
        if r1.get("success") and r1.get("changed"):
            current = r1["sorted"]
            result["sort_imports"] = "applied"

        # 2. black
        r2 = self.format_code(current)
        if r2.get("success") and r2.get("changed"):
            current = r2["formatted"]
            result["format_code"] = "applied"

        # 3. simple improvements
        r3 = self.simple_improvements(current)
        if r3.get("changed"):
            current = r3["code"]
            result["simple_improvements"] = r3["improvements"]

        result["final"] = current
        result["changed"] = current != code
        return result


# ============================================================
# Тест
# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print("Тест Debugger + Refactorer")
    print("=" * 60)

    debugger = CodeDebugger()
    refactorer = CodeRefactorer()

    # Тестовые коды
    test_codes = [
        ("Хороший код", 'def add(a, b):\n    return a + b\n\nprint(add(2, 3))\n'),
        ("SyntaxError", 'def add(a, b:\n    return a + b\n'),
        ("NameError", 'print(undefined_var)\n'),
        ("TypeError", 'x = "5" + 3\n'),
        ("ZeroDivisionError", 'print(10 / 0)\n'),
        ("IndexError", 'x = [1, 2, 3]\nprint(x[10])\n'),
        ("Плохой стиль", 'import os\nimport sys\ndef  foo( a,b ):\n    return a+b\n'),
    ]

    for name, code in test_codes:
        print(f"\n--- {name} ---")
        print(f"  Код: {code[:50]}...")

          # Запуск (только если нет импортов)
        has_imports = "import " in code or "from " in code
        if has_imports:
            print(f"  ⚠️  Импорты — sandbox пропущен")
            result = {"success": True, "output": ""}
        else:
            result = debugger.run_sandbox(code)

        if result.get("success"):
            print(f"  ✅ Успешно")
            if result.get("output"):
                print(f"  Output: {result['output'].strip()}")
        else:
            print(f"  ❌ Ошибка: {result['error_type']}")
            analysis = debugger.analyze_error(result)
            print(f"  Анализ:")
            for s in analysis["suggestions"]:
                print(f"    - {s}")

        # Рефакторинг (только для валидного кода)
        if result.get("success"):
            ref = refactorer.full_refactor(code)
            if ref.get("changed"):
                print(f"  🔧 Рефакторинг:")
                for k, v in ref.items():
                    if k in ("original", "final", "changed"):
                        continue
                    print(f"    {k}: {v}")

    print()
    print("=" * 60)
    print("Debugger + Refactorer работают.")
    print("=" * 60)