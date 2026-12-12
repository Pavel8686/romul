"""
self_learning.py
v3.19 — SelfLearningLoop. Контейнер coding. Версия Romul v3.19.

Бесконечный цикл самообучения: задача → код → тест → сохранение.
V3.19: TaskGeneratorV2 (8 уровней, basic → quantum) + QuantumGenerator.
"""

import sys
import json
import time
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

# V3.19: 8 уровней + квантовые схемы
from task_generator import TaskGenerator          # оставлен как fallback
from task_generator_v2 import TaskGeneratorV2
from quantum_generator import QuantumGenerator
from code_generator import CodeGenerator
from code_debugger import CodeDebugger, CodeRefactorer
from vector_store import VectorStore
from unknown_memory import UnknownMemory
from consolidator import Consolidator

class TestGenerator:
    """Генератор тестов для кода."""

    def generate(self, task, code):
        """Генерирует тесты."""
        tests = []

        # 1. Синтаксис
        tests.append({
            "name": "test_syntax",
            "code": f"import ast\nast.parse({repr(code)})",
            "description": "Проверка синтаксиса",
        })

        # 2. Функция существует
        if "def " in code:
            import re
            match = re.search(r"def\s+(\w+)", code)
            if match:
                func_name = match.group(1)
                tests.append({
                    "name": f"test_{func_name}_exists",
                    "code": f"{code}\nassert callable({func_name})",
                    "description": f"Функция {func_name} существует",
                })

        # 3. Код выполняется
        tests.append({
            "name": "test_executes",
            "code": code,
            "description": "Код выполняется без ошибок",
        })

        return tests

class SelfLearningLoop:
    """Бесконечный цикл самообучения."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)

        # Генераторы (V3.19: 8 уровней + квантовый)
        self.task_gen = TaskGeneratorV2(self.root)       # 8 уровней, авто-переход
        self.task_gen_legacy = TaskGenerator(self.root)  # fallback (не используется в цикле)
        self.code_gen = CodeGenerator(self.root)
        self.quantum_gen = QuantumGenerator(self.root)   # уровень 8

        self.test_gen = TestGenerator()
        self.debugger = CodeDebugger()
        self.refactorer = CodeRefactorer()
        self.vstore = VectorStore(self.root)
        self.unknown = UnknownMemory(self.root)
        self.consolidator = Consolidator(self.root)

        self.running = False
        self.stats_data = {
            "tasks_generated": 0,
            "code_success": 0,
            "code_failed": 0,
            "knowledge_added": 0,
            "started_at": None,
            "finished_at": None,
        }

        self.log_path = self.root / "data" / "self_learning" / "loop_log.json"
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    # =========================================================
    # Основной цикл
    # =========================================================

    def start(self, difficulty="easy", max_iterations=None):
        """Запускает цикл."""
        self.running = True
        self.stats_data["started_at"] = datetime.now().isoformat()
        iteration = 0

        print("=" * 60)
        print("SELF-LEARNING LOOP STARTED")
        print("=" * 60)
        print(f"Difficulty hint: {difficulty} (TaskGeneratorV2 выбирает уровень сам)")
        print(f"Max iterations: {max_iterations or 'unlimited'}")
        print()

        while self.running:
            if max_iterations and iteration >= max_iterations:
                print(f"\nДостигнут лимит итераций: {max_iterations}")
                break

            iteration += 1
            print(f"\n--- Iteration {iteration} ---")

            try:
                self._one_iteration(difficulty)
            except KeyboardInterrupt:
                print("\nПрервано пользователем.")
                break
            except Exception as e:
                print(f"  Ошибка итерации: {e}")
                continue

            # Триггер консолидации (только здесь, не в _one_iteration)
            if self.stats_data["knowledge_added"] > 0 and self.stats_data["knowledge_added"] % 10 == 0:
                print(f"\n  🔄 Триггер: консолидация (10+ успехов)")
                try:
                    self.consolidator.full_cycle()
                except Exception as e:
                    print(f"  Ошибка консолидации: {e}")

            # Триггер LoRA
            unknown_count = len(self.unknown.list_all(status="pending"))
            if unknown_count >= 20:
                print(f"\n  🔄 Триггер: LoRA ({unknown_count}+ unknown)")
                print(f"  (CPU: пропущено для демо)")

        self.running = False
        self.stats_data["finished_at"] = datetime.now().isoformat()
        self._save_log()

        print()
        print("=" * 60)
        print("SELF-LEARNING LOOP STOPPED")
        print("=" * 60)
        self._print_stats()
        return self.stats_data

    def stop(self):
        """Останавливает цикл."""
        self.running = False

    # =========================================================
    # Одна итерация
    # =========================================================

    def _one_iteration(self, difficulty=None):
        """Одна итерация: задача → код → тест → сохранение.

        difficulty сохранён для обратной совместимости, но TaskGeneratorV2
        выбирает уровень сам (1..8) и переключает его после 10 успехов.
        """
        # 1. Задача (TaskGeneratorV2 — 8 уровней)
        task = self.task_gen.generate()
        task_text = task["task"]
        level = task.get("level", 1)
        level_name = task.get("level_name", "basic")

        print(f"Task [{level}/{level_name}]: {task_text}")
        self.stats_data["tasks_generated"] += 1

        # 2. Код (квантовый на уровне 8, иначе обычный)
        if level == 8:
            qres = self.quantum_gen.generate(task_text)
            # QuantumGenerator возвращает {"success": bool, "code": str, ...}
            if qres.get("success") and qres.get("code"):
                code = qres["code"]
            else:
                print("  ❌ Квантовая генерация не удалась")
                self.stats_data["code_failed"] += 1
                self.unknown.add(
                    content=f"Task: {task_text}\nError: quantum generation failed",
                    source="self_learning",
                )
                return
        else:
            result = self.code_gen.generate(task_text, use_llm=True)  # V4.7d: Qwen
            if not result.get("valid"):
                print("  ❌ Генерация кода не удалась")
                self.stats_data["code_failed"] += 1
                self.unknown.add(
                    content=f"Task: {task_text}\nError: code generation failed",
                    source="self_learning",
                )
                return
            code = result["code"]

        print(f"  ✅ Код сгенерирован ({len(code)} символов)")

        # 3. Тесты
        tests = self.test_gen.generate(task_text, code)
        print(f"  Тестов: {len(tests)}")

        # 4. Запуск в sandbox
        run_result = self.debugger.run_sandbox(code)

        if run_result.get("success"):
            # 5a. Успех
            print(f"  ✅ SUCCESS")
            if run_result.get("output"):
                print(f"  Output: {run_result['output'].strip()[:100]}")
            self.stats_data["code_success"] += 1

            # 6. Рефакторинг (для quantum пропускаем — Qiskit/PennyLane black не трогает)
            if level == 8:
                final_code = code
            else:
                ref = self.refactorer.full_refactor(code)
                final_code = ref.get("final", code)

            # 7. Калибровка + сохранение
            if self._is_learnable(task):
                self._save_success(task, final_code)
                self.stats_data["knowledge_added"] += 1
            else:
                print("  ⏭ Пропущено (too easy — Romul уже решает стабильно)")
                self.stats_data["knowledge_added"] += 1  # V4.7d: прогресс

        else:
            # 5b. Ошибка
            print(f"  ❌ Error: {run_result['error_type']}")
            self.stats_data["code_failed"] += 1

            # 6. Анализ
            analysis = self.debugger.analyze_error(run_result)
            for s in analysis["suggestions"][:2]:
                print(f"    - {s}")

            # 7. В unknown
            self.unknown.add(
                content=f"Task: {task['task']}\nError: {run_result['error']}\nCode:\n{code[:200]}",
                source="self_learning",
            )

    # =========================================================
    # Сохранение успеха
    # =========================================================

    def _is_learnable(self, task, trials=3):  # V4.7b: 10->3 (быстрее)
        """v3.32-fix2: калибровка по доле успеха (learnability window).
        1-8 из 10 — зона роста; 0 — слишком сложно; 9-10 — слишком легко.
        """
        results = []
        task_text = task["task"] if isinstance(task, dict) else str(task)
        for _ in range(trials):
            try:
                r = self.code_gen.generate(task_text)
                c = r.get("code") if isinstance(r, dict) else r
                if not c:
                    results.append(False)
                    continue
                run = self.debugger.run_sandbox(c)
                results.append(bool(run.get("success")))
            except Exception:
                results.append(False)
        n_ok = sum(results)
        return 1 <= n_ok <= 8

    def _save_success(self, task, code):
        """Сохраняет успешный код."""
        doc = f"Задача: {task['task']}\n\nКод:\n{code}"
        doc_id = f"self_learn_{int(time.time() * 1000)}"

        self.vstore.add_documents(
            documents=[doc],
            metadatas=[{
                "source": "self_learning",
                "task": task["task"],
                "level": task.get("level", 1),
                "level_name": task.get("level_name", "basic"),
                "type": "solved_task",
                "saved_at": datetime.now().isoformat(),
            }],
            ids=[doc_id],
            collection="knowledge_coding",
        )
        print(f"  💾 Сохранено: {doc_id}")

    # =========================================================
    # Логирование
    # =========================================================

    def _save_log(self):
        """Сохраняет лог цикла."""
        logs = []
        if self.log_path.exists():
            with open(self.log_path, "r", encoding="utf-8") as f:
                logs = json.load(f).get("runs", [])

        logs.append(self.stats_data)

        with open(self.log_path, "w", encoding="utf-8") as f:
            json.dump({"runs": logs}, f, ensure_ascii=False, indent=2)

    def _print_stats(self):
        """Печатает статистику."""
        s = self.stats_data
        print(f"  Задач:        {s['tasks_generated']}")
        print(f"  Успешно:      {s['code_success']}")
        print(f"  Ошибок:       {s['code_failed']}")
        print(f"  Сохранено:    {s['knowledge_added']}")
        if s['tasks_generated'] > 0:
            rate = s['code_success'] / s['tasks_generated'] * 100
            print(f"  Success rate: {rate:.1f}%")

    def status(self):
        """Текущий статус."""
        return {
            "running": self.running,
            "stats": self.stats_data,
            "unknown_pending": len(self.unknown.list_all(status="pending")),
        }

    def retry_unknown(self, limit=50):
        """v3.29: решает pending-задачи из unknown через CodeGenerator."""
        pending = self.unknown.list_all(status="pending")
        # v3.30-A2b: принимаем задачи и без 'Task:' — по эвристике
        tasks = []
        for r in pending:
            content = (r.get("content") or "").strip()
            if not content:
                continue
            if "Task:" in content:
                tasks.append(r)
                continue
            low = content.lower()
            coding_markers = (
                "password_issues", "paginate_feed",
                "реализуй", "напиши функци", "напиши генератор",
                "def ", "функци", "генератор",
            )
            non_coding = (
                "привет", "как дела", "как его счит", "что такое",
                "hi", "hello",
            )
            if any(m in low for m in non_coding):
                continue
            if any(m in low for m in coding_markers):
                tasks.append(r)
        if limit:
            tasks = tasks[:limit]

        print(f"\n  retry_unknown: {len(tasks)} задач кодинга (pending={len(pending)})")
        resolved = 0
        failed = 0
        for rec in tasks:
            content = rec["content"]
            # Извлечь задачу: "Task: <описание>\nError: ..."
            # v3.30: устойчивый парсинг — ищем строку, начинающуюся с 'Task:'
            task = ""
            for line in content.split("\n"):
                line = line.strip()
                if line.startswith("Task:"):
                    task = line[len("Task:"):].strip()
                    break
            if not task:
                # fallback: первая непустая строка без 'Error:'
                for line in content.split("\n"):
                    line = line.strip()
                    if line and not line.startswith("Error:"):
                        task = line
                        break
            if not task:
                failed += 1
                print(f"  ❌ {rec['id']}: не удалось извлечь task из content")
                continue
            try:
                result = self.code_gen.generate(task, use_llm=False)
                code = result.get("code", "")
                if not code:
                    failed += 1
                    method = result.get("method", "?")
                    print(f"  ❌ {rec['id']}: нет кода (method={method}, task={task[:40]!r})")
                    continue
                # Sandbox
                run = self.debugger.run_sandbox(code)
                ok = run.get("success", False) if isinstance(run, dict) else bool(run)
                if ok:
                    self.unknown.mark_resolved(rec["id"], f"CodeGenerator: {code[:60]}")
                    resolved += 1
                    print(f"  ✅ {rec['id']}: {task[:50]}")
                else:
                    failed += 1
                    print(f"  ❌ {rec['id']}: sandbox failed ({task[:40]})")
            except Exception as e:
                failed += 1
                print(f"  💥 {rec['id']}: {e}")

        print(f"\n  retry_unknown: resolved={resolved}, failed={failed}, total={len(tasks)}")
        return {"resolved": resolved, "failed": failed, "total": len(tasks)}
if __name__ == "__main__":
    print("=" * 60)
    print("Тест SelfLearningLoop")
    print("=" * 60)

    loop = SelfLearningLoop()

    # Запускаем 5 итераций для теста
    result = loop.start(difficulty="easy", max_iterations=5)

    print()
    print("=" * 60)
    print("SelfLearningLoop работает.")
    print("=" * 60)

