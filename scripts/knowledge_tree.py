# G:\Romul\scripts\knowledge_tree.py
"""Romul v4.20 — Knowledge Tree: обёртка над evolution_engine + CLI."""
from __future__ import annotations
import json, os, sys

_ROOT = r"G:\Romul"
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from scripts.evolution_engine import EvolutionEngine, Hypothesis


class KnowledgeTree:
    def __init__(self, tree_dir: str = "data/knowledge_tree"):
        self.tree_dir = tree_dir
        os.makedirs(tree_dir, exist_ok=True)
        self.engine = EvolutionEngine(tree_dir=tree_dir)

    def evolve(self, category: str, generations: int = 2, population_size: int = 5) -> dict:
        return self.engine.evolve_branch(category, generations, population_size)

    def status(self, category: str) -> dict:
        path = os.path.join(self.tree_dir, f"{category}.json")
        if not os.path.exists(path):
            return {"category": category, "verified": 0, "failed": 0, "nodes": 0}
        with open(path, "r", encoding="utf-8") as f:
            t = json.load(f)
        return {
            "category": category,
            "verified": len(t.get("verified", [])),
            "failed": len(t.get("failed", [])),
            "nodes": len(t.get("nodes", {})),
        }

    def retry_failed(self, category: str) -> dict:
        return self.engine.retry_failed(category)


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="Romul Knowledge Tree CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    ev = sub.add_parser("evolve")
    ev.add_argument("category")
    ev.add_argument("--generations", type=int, default=2)
    ev.add_argument("--population", type=int, default=5)

    st = sub.add_parser("status")
    st.add_argument("category")

    rf = sub.add_parser("retry-failed")
    rf.add_argument("category")

    args = p.parse_args()
    kt = KnowledgeTree()
    if args.cmd == "evolve":
        print(json.dumps(kt.evolve(args.category, args.generations, args.population),
                         ensure_ascii=False, indent=2))
    elif args.cmd == "status":
        print(json.dumps(kt.status(args.category), ensure_ascii=False, indent=2))
    elif args.cmd == "retry-failed":
        print(json.dumps(kt.retry_failed(args.category), ensure_ascii=False, indent=2))