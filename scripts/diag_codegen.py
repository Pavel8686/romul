"""V4.1: диагностика CodeGenerator — что возвращает generate()."""
import sys
sys.path.insert(0, "scripts")
from pathlib import Path

root = Path(__file__).resolve().parent.parent
from code_generator import CodeGenerator

gen = CodeGenerator(root)
for task in ["сложение двух чисел", "цикл for", "бинарный поиск"]:
    print(f"\n=== {task!r} ===")
    try:
        result = gen.generate(task)
        print(f"  type: {type(result).__name__}")
        print(f"  repr: {repr(result)[:300]}")
        if isinstance(result, dict):
            print(f"  keys: {list(result.keys())}")
            for k, v in result.items():
                print(f"    {k!r}: {type(v).__name__} = {repr(v)[:150]}")
    except Exception as e:
        import traceback
        print(f"  FAIL: {e}")
        print(traceback.format_exc())