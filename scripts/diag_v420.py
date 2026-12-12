# G:\Romul\scripts\diag_v420.py
"""Диагностика Romul v4.20: расхождение метрик, сигнатуры классов."""
import os, sys, json, inspect

_ROOT = r"G:\Romul"
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

def main():
    # 1. ChromaDB — реальные counts
    import chromadb
    c = chromadb.PersistentClient(path=os.path.join(_ROOT, "data", "vector_db"))
    print("=== ChromaDB ===")
    for col in c.list_collections():
        print(f"  {col.name}: {col.count()}")

    # 2. Сигнатуры классов
    print("\n=== Сигнатуры ===")
    from scripts.test_generator import TestGenerator
    tg = TestGenerator()
    print("TestGenerator methods:", [m for m in dir(tg) if not m.startswith("_")])
    print("  generate signature:", inspect.signature(tg.generate) if hasattr(tg, "generate") else "NO generate")
    print("  generate_for signature:", inspect.signature(tg.generate_for) if hasattr(tg, "generate_for") else "NO generate_for")

    from scripts.sandbox import run as sandbox_run
    print("sandbox.run signature:", inspect.signature(sandbox_run))

    from scripts.code_generator import CodeGenerator
    cg = CodeGenerator()
    print("CodeGenerator.generate signature:", inspect.signature(cg.generate))

    from scripts.meta_critic import MetaCritic
    mc = MetaCritic()
    print("MetaCritic.assess signature:", inspect.signature(mc.assess))

    from scripts.world_model import WorldModel
    wm = WorldModel()
    print("WorldModel methods:", [m for m in dir(wm) if not m.startswith("_")])
    if hasattr(wm, "predict"):
        print("  predict signature:", inspect.signature(wm.predict))

    from scripts.replay_buffer import ReplayBuffer
    rb = ReplayBuffer()
    print("ReplayBuffer.add signature:", inspect.signature(rb.add))

    from scripts.code_reviewer import CodeReviewer
    cr = CodeReviewer()
    print("CodeReviewer.review signature:", inspect.signature(cr.review) if hasattr(cr, "review") else "NO review")

    # 3. TestGenerator — количество шаблонов
    if hasattr(tg, "TEMPLATES"):
        print(f"\nTestGenerator.TEMPLATES: {len(tg.TEMPLATES)} шаблонов")
        print("  ключи:", list(tg.TEMPLATES.keys()))

if __name__ == "__main__":
    main()