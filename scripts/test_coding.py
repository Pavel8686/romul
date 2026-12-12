"""V4.1: тесты coding — CodeGenerator + Qwen.
3 уровня: easy, medium, hard.
Проверяем: (1) Router → coding, (2) CodeGenerator → код, (3) ast.parse → валидный.
"""
import sys, ast
sys.path.insert(0, "scripts")
from pathlib import Path

root = Path(__file__).resolve().parent.parent
from router import Router
from code_generator import CodeGenerator

TESTS = {
    "easy": [
        ("сложение двух чисел", "add"),
        ("цикл for от 1 до 10", "for"),
        ("проверка чётности", "even"),
    ],
    "medium": [
        ("бинарный поиск", "binary"),
        ("проверка палиндрома", "palindrome"),
        ("сортировка пузырьком", "bubble"),
    ],
    "hard": [
        ("класс Stack с push/pop/peek", "Stack"),
        ("мемоизация (кеш)", "memoize"),
        ("обход бинарного дерева in-order", "inorder"),
    ],
}

def main():
    router = Router(root)
    gen = CodeGenerator(root)

    total, ok = 0, 0
    for level, tasks in TESTS.items():
        print(f"\n{'='*60}")
        print(f"LEVEL: {level}")
        print(f"{'='*60}")
        for i, (task, expected) in enumerate(tasks, 1):
            total += 1
            # 1. Router
            route = router.classify(task)
            is_coding = route.get("category") == "coding"
            print(f"\n[{level}-{i}] {task}")
            print(f"  Router: {route.get('category')} (conf={route.get('confidence')}) "
                  f"{'OK' if is_coding else 'FAIL'}")
            # 2. CodeGenerator
            try:
                code = gen.generate(task)
            except Exception as e:
                print(f"  CodeGenerator: FAIL ({e})")
                continue
            if not code:
                print(f"  CodeGenerator: FAIL (empty)")
                continue
            print(f"  CodeGenerator: {len(code)} символов")
            # 3. ast.parse
            try:
                ast.parse(code)
                valid = "OK"
                ok += 1
            except SyntaxError as e:
                valid = f"FAIL (SyntaxError: {e.msg}, line {e.lineno})"
            print(f"  ast.parse: {valid}")
            # 4. Показать код (первые 200 символов)
            print(f"  Код:\n{code[:200]}{'...' if len(code) > 200 else ''}")

    print(f"\n{'='*60}")
    print(f"ИТОГО: {ok}/{total} валидных")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()