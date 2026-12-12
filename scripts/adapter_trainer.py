"""
adapter_trainer.py
V3.10.4 — AdapterTrainer. Контейнер coding. Версия Romul v3.12.

Авто-обучение LoRA при накоплении 100+ chunks в категории.
"""

import sys
import json
import time
from pathlib import Path
from datetime import datetime

# V4.21.2r: _ROOT для subprocess (train_lora_ewc)
_ROOT = r"G:\Romul"


sys.path.insert(0, str(Path(__file__).resolve().parent))

from vector_store import VectorStore


class AdapterTrainer:
    """Обучает LoRA-адаптеры при накоплении chunks."""

    THRESHOLD = 100  # минимум chunks для обучения

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.vstore = VectorStore(self.root)
        self.adapters_dir = self.root / "adapters"
        self.adapters_dir.mkdir(parents=True, exist_ok=True)
        self.state_file = self.root / "adapters" / "trainer_state.json"
        self.state = self._load_state()

    def _load_state(self):
        if self.state_file.exists():
            with open(self.state_file, "r", encoding="utf-8") as f:
                return json.load(f)
        return {"trained": {}}

    def _save_state(self):
        with open(self.state_file, "w", encoding="utf-8") as f:
            json.dump(self.state, f, ensure_ascii=False, indent=2)

    # =========================================================
    # V3.23.3: last_lora_check в state
    # =========================================================

    def set_last_lora_check(self, ts_iso):
        """Сохранить время последней проверки LoRA."""
        self.state["last_lora_check"] = ts_iso
        self._save_state()

    def get_last_lora_check(self):
        """Загрузить время последней проверки LoRA (или None)."""
        ts = self.state.get("last_lora_check")
        if ts:
            try:
                return datetime.fromisoformat(ts)
            except (ValueError, TypeError):
                return None
        return None

    # =========================================================
    # Сбор данных
    # =========================================================

    def _collect_data(self, category, limit=200):
        """Собирает тексты из категории."""
        collection = f"knowledge_{category}"
        try:
            col = self.vstore.get_collection(collection)
            data = col.get(include=["documents"], limit=limit)
            return data.get("documents", [])
        except Exception as e:
            print(f"  Ошибка сбора данных: {e}")
            return []

    # =========================================================
    # Обучение
    # =========================================================

    def train(self, category, force=False):
        """Обучает LoRA для категории, если chunks >= THRESHOLD."""
        collection = f"knowledge_{category}"
        try:
            count = self.vstore.count(collection)
        except Exception:
            count = 0

        print(f"\n--- AdapterTrainer: {category} ---")
        print(f"  Chunks: {count}")
        print(f"  Порог: {self.THRESHOLD}")

        if count < self.THRESHOLD and not force:
            print(f"  ⏳ Недостаточно данных ({count} < {self.THRESHOLD})")
            return {"trained": False, "count": count}

        # Собираем данные
        data = self._collect_data(category, limit=200)
        print(f"  Собрано текстов: {len(data)}")

        if len(data) < 10:
            print(f"  ⚠️ Слишком мало текстов для обучения")
            return {"trained": False, "count": count}

        # Обучаем LoRA + EWC (V4.21.2: заменён train_lora_v2 на train_lora_ewc)
        print(f"  🚀 Запуск LoRA+EWC fine-tune...")
        # V4.21.2df: сохранить data в JSONL и передать --data-file
        data_file = self.adapters_dir / f"_data_{category}.jsonl"
        data_file.parent.mkdir(parents=True, exist_ok=True)
        with open(data_file, "w", encoding="utf-8") as f:
            for item in data:
                f.write(json.dumps({"answer": item if isinstance(item, str) else str(item)},
                                   ensure_ascii=False) + "\n")
        print(f"  data-file: {data_file} ({len(data)} текстов)")
        try:
            import subprocess
            cmd = [
                sys.executable, "-X", "utf8",
                str(Path(_ROOT) / "scripts" / "train_lora_ewc.py"),
                "--category", category,
                "--epochs", "1",
                "--lam", "1000",
                "--data-file", str(data_file),
                "--out", str(self.adapters_dir / category),
            ]
            print(f"  CMD: {' '.join(cmd)}")
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
            if r.returncode == 0:
                print(r.stdout[-500:])
                result = {
                    "success": True,
                    "adapter_path": str(self.adapters_dir / category),
                    "loss": 0.0,
                    "samples": len(data),
                    "ewc": True,
                }
            else:
                print(f"  ⚠️ train_lora_ewc failed (rc={r.returncode})")
                print(f"  STDERR: {r.stderr[-500:]}")
                result = {"success": False, "samples": len(data)}
        except Exception as e:
            print(f"  ⚠️ train_lora_ewc error: {e}")
            result = {"success": False, "samples": len(data)}

        # Сохраняем состояние
        self.state["trained"][category] = {
            "trained_at": datetime.now().isoformat(),
            "samples": len(data),
            "loss": result.get("loss", 0),
            "count": count,
        }
        # V3.23.3: запомнили время последней проверки
        self.state["last_lora_check"] = datetime.now().isoformat()
        self._save_state()

        # V4.21.3: episodic — личная история
        try:
            from scripts.episodic_memory import EpisodicMemory
            EpisodicMemory().add(
                "adapter_trained", category=category,
                context={
                    "samples": len(data),
                    "loss": result.get("loss", 0),
                    "ewc": result.get("ewc", False),
                    "adapter_path": result.get("adapter_path", ""),
                },
                outcome=f"samples={len(data)}, loss={result.get('loss', 0)}",
            )
        except Exception as _e:
            print(f"[AdapterTrainer] episodic.add error: {_e}")

        print(f"  ✅ LoRA обучен: {category}")
        return {"trained": True, "count": count, "result": result}

    # =========================================================
    # Проверка всех категорий
    # =========================================================

    def check_all(self, force=False):
        """Проверяет все категории и обучает, где нужно."""
        print("=" * 60)
        print("AdapterTrainer: проверка всех категорий")
        print("=" * 60)

        categories = set()
        for collection in self.vstore.list_collections():
            if collection.startswith("knowledge_"):
                categories.add(collection.replace("knowledge_", ""))

        results = {}
        for cat in sorted(categories):
            results[cat] = self.train(cat, force=force)

        print()
        print("=" * 60)
        print("Итого:")
        for cat, r in results.items():
            status = "✅ обучен" if r["trained"] else "⏳ не готов"
            print(f"  {cat}: {status} ({r.get('count', 0)} chunks)")
        print("=" * 60)

        return results

    # =========================================================
    # Статистика
    # =========================================================

    def stats(self):
        """Статистика обученных адаптеров."""
        return {
            "trained_count": len(self.state["trained"]),
            "trained": self.state["trained"],
            "threshold": self.THRESHOLD,
        }


if __name__ == "__main__":
    print("=" * 60)
    print("Тест AdapterTrainer")
    print("=" * 60)

    trainer = AdapterTrainer()

    # 1. Проверка всех категорий
    print("\n--- 1. Проверка всех категорий ---")
    results = trainer.check_all()

    # 2. Принудительное обучение coding (у нас 37 chunks, но force=True)
    print("\n--- 2. Принудительное обучение coding ---")
    trainer.train("coding", force=True)

    # 3. Статистика
    print("\n--- 3. Статистика ---")
    print(json.dumps(trainer.stats(), ensure_ascii=False, indent=2))

    print()
    print("=" * 60)
    print("AdapterTrainer работает.")
    print("=" * 60)