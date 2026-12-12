import sys
from pathlib import Path
sys.path.insert(0, str(Path("scripts").resolve()))
from code_generator import CodeGenerator

cg = CodeGenerator()
for task in ["напиши функцию для факториала", "напиши функцию для FizzBuzz", "напиши функцию для проверки простого числа"]:
    print(f"\n=== {task} ===")
    r = cg.generate(task, use_llm=False)
    print(f"template: {r.get('template')}")
    print(f"code:\n{r.get('code', 'NO CODE')}")
