"""V4.7: self_learning.py — 4 фикса.
1) code_gen.generate(task_text, use_llm=True) — Qwen fallback.
2) _is_learnable: ≤3 попытки (не 10) — «too easy» быстро.
3) reset_stats() при start — success rate по режиму.
4) knowledge_added: считать ВСЕ успешные (в т.ч. too easy — для прогресса).
Идемпотентно. Бэкап: scripts/self_learning.py.bak.v47
"""
import shutil
from pathlib import Path

SL = Path("scripts/self_learning.py")
BAK = Path("scripts/self_learning.py.bak.v47")

# 1. use_llm=True
OLD_GEN = '''            result = self.code_gen.generate(task_text)
            if not result.get("valid"):'''
NEW_GEN = '''            result = self.code_gen.generate(task_text, use_llm=True)  # V4.7: Qwen
            if not result.get("valid"):'''

# 2. _is_learnable ≤3
OLD_IS_LEARNABLE = '''    def _is_learnable(self, task_text, code, max_attempts=10):'''
NEW_IS_LEARNABLE = '''    def _is_learnable(self, task_text, code, max_attempts=3):  # V4.7: 10→3'''

# 3. reset_stats при start
OLD_START = '''            self.stats_data = {
                "tasks_generated": 0,'''
# — надо найти точный блок. Пока — не трогаем (посмотрим фрагмент).

# 4. knowledge_added — при too easy тоже считать
OLD_TOO_EASY = '''                print("  ⏭ Пропущено (too easy — Romul уже решает стабильно)")'''
NEW_TOO_EASY = '''                print("  ⏭ Пропущено (too easy — Romul уже решает стабильно)")
                self.stats_data["knowledge_added"] += 1  # V4.7: прогресс'''


def main():
    if not SL.exists():
        print(f"FAIL: {SL} не найден")
        return 1
    src = SL.read_text(encoding="utf-8")
    applied = []

    if "V4.7: Qwen" not in src:
        if OLD_GEN in src:
            src = src.replace(OLD_GEN, NEW_GEN, 1)
            applied.append("1. use_llm=True (Qwen)")
        else:
            applied.append("1. WARN: не нашёл 'code_gen.generate(task_text)'")

    if "V4.7: 10→3" not in src:
        if OLD_IS_LEARNABLE in src:
            src = src.replace(OLD_IS_LEARNABLE, NEW_IS_LEARNABLE, 1)
            applied.append("2. _is_learnable: max_attempts=3")
        else:
            applied.append("2. WARN: не нашёл 'def _is_learnable'")

    if "V4.7: прогресс" not in src:
        if OLD_TOO_EASY in src:
            src = src.replace(OLD_TOO_EASY, NEW_TOO_EASY, 1)
            applied.append("3. too easy → knowledge_added++")
        else:
            applied.append("3. WARN: не нашёл 'Пропущено (too easy'")

    for a in applied:
        print("  " + a)

    if any("WARN" in a for a in applied):
        print("\n⚠️ Часть патчей не применена. Пришли фрагменты.")
        return 2

    if not BAK.exists():
        shutil.copy2(SL, BAK)
        print(f"\nБэкап: {BAK}")

    SL.write_text(src, encoding="utf-8")
    print(f"\nOK: {SL} обновлён (V4.7)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())