"""V4.1b: тесты coding — CodeGenerator возвращает dict, извлекаем code."""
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

def _extract_code(result):
    """CodeGenerator может вернуть str / dict / None."""
    if result is None:
        return ""
    if isinstance(result, str):
        return result
    if isinstance(result, dict):
        return result.get("code") or ""
    return str(result)

def main():
    router = Router(root)
    gen = CodeGenerator(root)
    total, ok, router_ok = 0, 0, 0
    for level, tasks in TESTS.items():
        print(f"\n{'='*60}\nLEVEL: {level}\n{'='*60}")
        for i, (task, expected) in enumerate(tasks, 1):
            total += 1
            route = router.classify(task)
            is_coding = route.get("category") == "coding"
            if is_coding:
                router_ok += 1
            print(f"\n[{level}-{i}] {task}")
            print(f"  Router: {route.get('category')} (conf={route.get('confidence')}) "
                  f"{'OK' if is_coding else 'FAIL'}")
            try:
                raw = gen.generate(task)
            except Exception as e:
                print(f"  CodeGenerator: FAIL ({type(e).__name__}: {e})")
                continue
            code = _extract_code(raw)
            method = raw.get("method") if isinstance(raw, dict) else None
            if not code:
                err = raw.get("error") if isinstance(raw, dict) else None
                print(f"  CodeGenerator: FAIL (empty, method={method}, error={err!r})")
                continue
            print(f"  CodeGenerator: {len(code)} символов (method={method})")
            try:
                ast.parse(code)
                ok += 1
                valid = "OK"
            except SyntaxError as e:
                valid = f"FAIL (SyntaxError: {e.msg}, line {e.lineno})"
            print(f"  ast.parse: {valid}")
            print(f"  Код:\n{code[:250]}{'...' if len(code) > 250 else ''}")

    print(f"\n{'='*60}")
    print(f"ИТОГО: {ok}/{total} валидных, {router_ok}/{total} router→coding")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()