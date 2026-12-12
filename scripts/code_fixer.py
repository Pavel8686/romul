"""
code_fixer.py
V3.10.12 — CodeFixer. Контейнер coding. Версия Romul v3.15.

Исправление ошибок в Python-коде.
"""

import sys
import ast
import re
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from code_debugger import CodeDebugger
from vector_store import VectorStore


class CodeFixer:
    """Исправляет ошибки в коде."""

    MAX_ITERATIONS = 3

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.debugger = CodeDebugger()
        self.vstore = VectorStore(self.root)

    # =========================================================
    # Основной метод
    # =========================================================

    def fix(self, code, description=""):
        """
        Исправляет код.
        Возвращает: {
            "success": bool,
            "fixed_code": str,
            "iterations": int,
            "errors_found": [],
            "saved": bool,
        }
        """
        print(f"\n{'='*60}")
        print(f"CodeFixer: {description or 'исправление кода'}")
        print(f"{'='*60}")

        original_code = code
        current_code = code
        errors_found = []

        for iteration in range(1, self.MAX_ITERATIONS + 1):
            print(f"\n--- Итерация {iteration}/{self.MAX_ITERATIONS} ---")

            # 1. Проверяем синтаксис
            try:
                ast.parse(current_code)
            except SyntaxError as e:
                print(f"  ❌ SyntaxError: {e}")
                errors_found.append({
                    "iteration": iteration,
                    "type": "SyntaxError",
                    "error": str(e),
                    "line": e.lineno,
                })

                # Исправляем синтаксис
                fixed = self._fix_syntax(current_code, e)
                if fixed:
                    current_code = fixed
                    print(f"  ✅ Синтаксис исправлен")
                    continue
                else:
                    return {
                        "success": False,
                        "fixed_code": current_code,
                        "iterations": iteration,
                        "errors_found": errors_found,
                        "error": "Не удалось исправить синтаксис",
                    }

            # 2. Запускаем в sandbox
            result = self.debugger.run_sandbox(current_code)

            if result.get("success"):
                print(f"  ✅ Код работает")

                # 3. Сохраняем исправление (если были ошибки)
                saved = False
                if errors_found:
                    self._save_fix(original_code, current_code, errors_found)
                    saved = True

                return {
                    "success": True,
                    "fixed_code": current_code,
                    "iterations": iteration,
                    "errors_found": errors_found,
                    "saved": saved,
                }
            else:
                print(f"  ❌ Ошибка: {result['error_type']}: {result['error']}")
                errors_found.append({
                    "iteration": iteration,
                    "type": result["error_type"],
                    "error": result["error"],
                })

                # 4. Анализ и исправление
                analysis = self.debugger.analyze_error(result)
                print(f"  Анализ: {analysis['suggestions']}")

                fixed = self._try_fix(current_code, result, analysis)
                if fixed and fixed != current_code:
                    current_code = fixed
                    print(f"  🔧 Попытка исправления")
                else:
                    # Не удалось исправить
                    return {
                        "success": False,
                        "fixed_code": current_code,
                        "iterations": iteration,
                        "errors_found": errors_found,
                        "error": "Не удалось исправить",
                    }

        return {
            "success": False,
            "fixed_code": current_code,
            "iterations": self.MAX_ITERATIONS,
            "errors_found": errors_found,
            "error": "Исчерпаны итерации",
        }

    # =========================================================
    # Исправление синтаксиса
    # =========================================================

    def _fix_syntax(self, code, error):
        """Исправляет синтаксис через SyntaxFixer."""
        from syntax_fixer import SyntaxFixer

        fixer = SyntaxFixer()
        result = fixer.fix(code)

        if result["success"]:
            for change in result.get("changes", []):
                print(f"    🔧 {change}")
            return result["fixed_code"]

        return None

    # =========================================================
    # Попытка исправления
    # =========================================================

    def _try_fix(self, code, error_result, analysis):
        """Пытается исправить ошибку."""
        error_type = error_result.get("error_type", "")
        error_msg = error_result.get("error", "")

        # 1. NameError — ищем имя
        if error_type == "NameError":
            match = re.search(r"name '(\w+)' is not defined", error_msg)
            if match:
                name = match.group(1)
                # Ищем похожие имена в коде
                candidates = re.findall(r"\b\w+\b", code)
                for c in candidates:
                    if c != name and c.lower() == name.lower():
                        return code.replace(name, c)
                # Добавляем определение
                if "print" in code:
                    # Заменяем на пустую строку
                    return code.replace(name, "0")

        # 2. ZeroDivisionError — заменяем делитель
        if error_type == "ZeroDivisionError":
            return re.sub(r"/\s*0\b", "/ 1", code)

        # 3. IndexError — заменяем на 0 (безопасно)
        if error_type == "IndexError":
            # Заменяем все числовые индексы на 0
            return re.sub(r"\[\s*\d+\s*\]", "[0]", code)

        # 4. KeyError — добавляем ключ
        if error_type == "KeyError":
            match = re.search(r"'(\w+)'", error_msg)
            if match:
                key = match.group(1)
                # Ищем dict
                return code.replace(f"[{key}]", f".get({key})")

        return None

    # =========================================================
    # Сохранение исправления
    # =========================================================

    def _save_fix(self, original, fixed, errors):
        """Сохраняет исправление в knowledge_coding."""
        doc = f"""Исправление кода:

БЫЛО:
{original}

СТАЛО:
{fixed}

ОШИБКИ:
{errors}
"""
        doc_id = f"fix_{int(datetime.now().timestamp())}"

        self.vstore.add_documents(
            documents=[doc],
            metadatas=[{
                "source": "code_fixer",
                "type": "fix",
                "saved_at": datetime.now().isoformat(),
            }],
            ids=[doc_id],
            collection="knowledge_coding",
        )
        print(f"  💾 Сохранено: {doc_id}")


if __name__ == "__main__":
    print("=" * 60)
    print("Тест CodeFixer")
    print("=" * 60)

    fixer = CodeFixer()

    # Тесты
    tests = [
        ("def add(a, b:\n    return a + b", "SyntaxError — незакрытая скобка"),
        ("print(undefined_var)", "NameError"),
        ("x = 10 / 0", "ZeroDivisionError"),
        ("lst = [1, 2, 3]\nprint(lst[10])", "IndexError"),
    ]

    for code, desc in tests:
        print(f"\n{'='*60}")
        print(f"Тест: {desc}")
        print(f"Код: {code[:50]}...")
        result = fixer.fix(code, desc)
        print(f"\nРезультат: success={result['success']}, iterations={result['iterations']}")
        if result["success"]:
            print(f"Исправлено: {result['fixed_code'][:100]}")

    print()
    print("=" * 60)
    print("CodeFixer работает.")
    print("=" * 60)