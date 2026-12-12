# _merge_v329.py — v3.29: retry_unknown() с CodeGenerator
import ast
from pathlib import Path

SL = Path("scripts/self_learning.py")
CHAT = Path("scripts/chat.py")

# ===== 1. self_learning.py: retry_unknown() =====
src = SL.read_text(encoding="utf-8")
lines = src.splitlines()
print(f"self_learning.py: {len(lines)}")

# Найти конец status() — следующая def или конец класса
status_start = None
for i, l in enumerate(lines):
    if l.startswith("    def status(self):"):
        status_start = i
        break
assert status_start is not None, "status not found"

# Найти конец status() — следующая def после status_start
status_end = None
for j in range(status_start + 1, len(lines)):
    if lines[j].startswith("    def ") or lines[j].startswith("class "):
        status_end = j
        break
if status_end is None:
    status_end = len(lines)
print(f"status: {status_start+1}..{status_end}")

new_method = '''    def retry_unknown(self, limit=50):
        """v3.29: решает pending-задачи из unknown через CodeGenerator."""
        pending = self.unknown.list_all(status="pending")
        tasks = [r for r in pending if "Task:" in r.get("content", "")]
        if limit:
            tasks = tasks[:limit]

        print(f"\\n  retry_unknown: {len(tasks)} задач кодинга")
        resolved = 0
        failed = 0
        for rec in tasks:
            content = rec["content"]
            # Извлечь задачу: "Task: <описание>\\nError: ..."
            task = content.split("\\n")[0].replace("Task:", "").strip()
            if not task:
                failed += 1
                continue
            try:
                result = self.code_gen.generate(task, use_llm=False)
                code = result.get("code", "")
                if not code:
                    failed += 1
                    print(f"  ❌ {rec['id']}: нет кода ({task[:40]})")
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

        print(f"\\n  retry_unknown: resolved={resolved}, failed={failed}, total={len(tasks)}")
        return {"resolved": resolved, "failed": failed, "total": len(tasks)}

'''

new_sl = lines[:status_end] + new_method.split("\n") + lines[status_end:]
print(f"new self_learning.py: {len(new_sl)}")
assert 300 <= len(new_sl) <= 380, f"unexpected self_learning length: {len(new_sl)}"

SL.with_suffix(".py.bak_before_v329").write_text(src, encoding="utf-8")
new_src = "\n".join(new_sl) + "\n"
SL.write_text(new_src, encoding="utf-8")
ast.parse(new_src)
print("self_learning.py SYNTAX OK")

# ===== 2. chat.py: /learn retry-unknown =====
chat_src = CHAT.read_text(encoding="utf-8")
chat_lines = chat_src.splitlines()
print(f"chat.py: {len(chat_lines)}")

# Найти elif sub == "stop": в /learn
stop_idx = None
for i, l in enumerate(chat_lines):
    if i > 330 and i < 360 and 'elif sub == "stop":' in l:
        stop_idx = i
        break
assert stop_idx is not None, "/learn stop not found"
print(f"/learn stop at {stop_idx+1}")

# Вставить после print("Self-Learning остановлен.") (stop_idx + 2)
insert_idx = stop_idx + 2
assert "Self-Learning остановлен" in chat_lines[insert_idx], f"{insert_idx+1}: {chat_lines[insert_idx]!r}"

new_chat_lines = [
    '            elif sub == "retry-unknown":',
    '                limit = int(args[1]) if len(args) > 1 else 50',
    '                print(f"Запуск retry_unknown (limit={limit})...")',
    '                r = self.self_learning.retry_unknown(limit=limit)',
    '                print(f"  Результат: {r}")',
]

new_chat = chat_lines[:insert_idx + 1] + new_chat_lines + chat_lines[insert_idx + 1:]
print(f"new chat.py: {len(new_chat)}")
assert 990 <= len(new_chat) <= 1020, f"unexpected chat length: {len(new_chat)}"

CHAT.with_suffix(".py.bak_before_v329").write_text(chat_src, encoding="utf-8")
new_chat_src = "\n".join(new_chat) + "\n"
CHAT.write_text(new_chat_src, encoding="utf-8")
ast.parse(new_chat_src)
print("chat.py SYNTAX OK")
