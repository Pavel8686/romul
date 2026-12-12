"""
retrospection.py
B3.5 — Auto-Retrospection. Контейнер memory.

Romul возвращается к unknown-записям после консолидации:
ищет контекст в VectorStore, повышает записи, создаёт knowledge_blocks.
"""

import sys
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from unknown_memory import UnknownMemory
from vector_store import VectorStore


class Retrospection:
    """Автоматическое переосмысление unknown-записей."""

    def __init__(self, root=None, similarity_threshold=0.3, min_retries=3):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.unknown = UnknownMemory(self.root)
        self.vstore = VectorStore(self.root)
        self.threshold = similarity_threshold
        self.min_retries = min_retries

    def analyze_all(self, collections=None):
        """Прогоняет все pending-записи."""
        if collections is None:
            collections = ["knowledge_general", "knowledge_finance", "knowledge_coding"]

        pending = self.unknown.list_all(status="pending")
        print(f"\nRetrospection: {len(pending)} записей в очереди")

        resolved = 0
        discarded = 0
        for rec in pending:
            # V3.28: задачи кодинга — не для RAG, а для CodeGenerator
            content = rec.get("content", "")
            if "Task:" in content and "Error: code generation failed" in content:
                continue
            # V3.28: smalltalk / команды / мусор — не решать
            content_lower = content.lower().strip()
            SKIP_PATTERNS = [
                "привет", "как дела", "hello", "hi ",
                "version", "ls ", "python -c", "\\",
            ]
            if any(p in content_lower for p in SKIP_PATTERNS):
                continue
            if len(content_lower) < 5:
                continue
            # Защита от бесконечных попыток
            if rec["retries"] >= self.min_retries:
                self.unknown.mark_discard(rec["id"], "исчерпаны попытки")
                discarded += 1
                continue

            # Ищем контекст
            context = self._find_context(rec["content"], collections)
            rec["retries"] += 1
            rec["last_analyzed"] = datetime.now().isoformat()

            if context:
                self._resolve(rec, context)
                resolved += 1
            else:
                self.unknown.update(rec)

        print(f"  Разрешено: {resolved}")
        print(f"  Отброшено: {discarded}")
        return {"resolved": resolved, "discarded": discarded, "total": len(pending)}

    def _find_context(self, content, collections):
        """Ищет похожие фрагменты в VectorStore."""
        results = []
        for c in collections:
            for r in self.vstore.search(content, n_results=2, collection=c):
                if r["distance"] < self.threshold:
                    results.append(r)
        return results

    def _resolve(self, record, context):
        """Помечает запись как разрешённую и создаёт knowledge_block."""
        note = f"Найден контекст: {context[0]['document'][:100]}..."
        self.unknown.mark_resolved(record["id"], note)

        # Создаём knowledge_block
        block_id = f"block_resolved_{record['id']}"
        block_dir = self.root / "containers" / "memory" / "blocks" / block_id
        block_dir.mkdir(parents=True, exist_ok=True)

        meta = {
            "id": block_id,
            "type": "knowledge_block",
            "container": "memory",
            "created": datetime.now().strftime("%Y-%m-%d"),
            "version": "v1.2",
            "description": f"Переосмыслено: '{record['content']}'",
            "source": record["id"],
            "original_content": record["content"],
            "context": context[0]["document"][:200],
            "importance": 0.5,
            "links": [],
        }
        with open(block_dir / "meta.json", "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
        with open(block_dir / "links.json", "w", encoding="utf-8") as f:
            json.dump({"links": []}, f, ensure_ascii=False, indent=2)

        print(f"  ✅ Разрешено: {record['id']} ('{record['content'][:40]}')")


if __name__ == "__main__":
    print("=" * 60)
    print("Тест Retrospection")
    print("=" * 60)

    r = Retrospection()
    result = r.analyze_all()
    print()
    print("Результат:", result)

    print()
    print("=" * 60)
    print("Retrospection работает.")
    print("=" * 60)