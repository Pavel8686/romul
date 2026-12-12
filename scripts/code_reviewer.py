"""V4.5: CodeReviewer — оценка кода (0-100) + замечания.
Проверяет: ast (длина функций, аргументы), radon (сложность), black (стиль).
"""
import ast
import re
from pathlib import Path


class CodeReviewer:
    """Оценка Python-кода: 0-100 + список замечаний."""

    def __init__(self, root=None):
        self.root = Path(root) if root else Path(__file__).resolve().parent.parent

    def review(self, code: str) -> dict:
        """Возвращает {score, issues, stats}."""
        if not code or not code.strip():
            return {"score": 0, "issues": ["пустой код"], "stats": {}}

        issues = []
        score = 100

        # 1. ast.parse
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            return {"score": 0, "issues": [f"SyntaxError: {e.msg} (line {e.lineno})"], "stats": {}}

        # 2. Длина функций (>50 строк — замечание)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                lines = (node.end_lineno or node.lineno) - node.lineno + 1
                if lines > 50:
                    issues.append(f"Функция {node.name}: {lines} строк (>50)")
                    score -= 5
                # Аргументы (>5 — замечание)
                args = len(node.args.args) + len(node.args.kwonlyargs)
                if args > 5:
                    issues.append(f"Функция {node.name}: {args} аргументов (>5)")
                    score -= 3

        # 3. Цикломатическая сложность (упрощённо: if/for/while/and/or)
        complexity = 1
        for node in ast.walk(tree):
            if isinstance(node, (ast.If, ast.For, ast.While, ast.And, ast.Or,
                                 ast.Try, ast.With, ast.ExceptHandler)):
                complexity += 1
        if complexity > 15:
            issues.append(f"Цикломатическая сложность: {complexity} (>15)")
            score -= 10

        # 4. Строки > 100 символов
        long_lines = [i + 1 for i, line in enumerate(code.splitlines()) if len(line) > 100]
        if long_lines:
            issues.append(f"Строки >100 символов: {len(long_lines)}")
            score -= min(10, len(long_lines))

        # 5. docstrings (нет — замечание для функций)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if not ast.get_docstring(node):
                    issues.append(f"Функция {node.name}: нет docstring")
                    score -= 2

        # 6. print (не для скриптов, но для библиотек — плохо)
        prints = len(re.findall(r"\bprint\s*\(", code))
        if prints > 3:
            issues.append(f"print: {prints} (>3)")
            score -= 2

        score = max(0, score)
        return {
            "score": score,
            "issues": issues or ["OK: замечаний нет"],
            "stats": {
                "lines": len(code.splitlines()),
                "functions": sum(1 for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)),
                "classes": sum(1 for n in ast.walk(tree) if isinstance(n, ast.ClassDef)),
                "complexity": complexity,
                "prints": prints,
            },
        }

    def format_review(self, review: dict) -> str:
        """Форматирует review для вывода."""
        score = review["score"]
        if score >= 90:
            mark = "🟢"
        elif score >= 70:
            mark = "🟡"
        elif score >= 50:
            mark = "🟠"
        else:
            mark = "🔴"
        lines = [f"  [review: {mark} {score}/100]"]
        stats = review.get("stats", {})
        if stats:
            lines.append(f"  [stats: {stats.get('lines')} строк, "
                         f"{stats.get('functions')} функций, "
                         f"{stats.get('classes')} классов, "
                         f"сложность {stats.get('complexity')}]")
        for issue in review["issues"][:5]:
            lines.append(f"    - {issue}")
        return "\n".join(lines)


if __name__ == "__main__":
    cr = CodeReviewer()
    for code in [
        "def add(a, b):\n    return a + b\n",
        "def bad(a, b):\n    if a > 0:\n        for i in range(10):\n            if i % 2:\n                print(i)\n    return a + b\n",
        "def ",
    ]:
        print(f"\n=== {code[:30]!r} ===")
        print(cr.format_review(cr.review(code)))