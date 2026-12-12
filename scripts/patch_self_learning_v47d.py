"""V4.7d: self_learning.py — use_llm=True + too easy++ (точные OLD).
Идемпотентно. Бэкап: scripts/self_learning.py.bak.v47d
"""
import shutil
from pathlib import Path

SL = Path("scripts/self_learning.py")
BAK = Path("scripts/self_learning.py.bak.v47d")

OLD_GEN = '''            result = self.code_gen.generate(task_text)'''
NEW_GEN = '''            result = self.code_gen.generate(task_text, use_llm=True)  # V4.7d: Qwen'''

OLD_TOO = '''            else:
                print("  ⏭ Пропущено (too easy — Romul уже решает стабильно)")'''
NEW_TOO = '''            else:
                print("  ⏭ Пропущено (too easy — Romul уже решает стабильно)")
                self.stats_data["knowledge_added"] += 1  # V4.7d: прогресс'''


def main():
    if not SL.exists():
        print(f"FAIL: {SL} не найден")
        return 1
    src = SL.read_text(encoding="utf-8")
    applied = []

    if "V4.7d: Qwen" not in src:
        if OLD_GEN in src:
            src = src.replace(OLD_GEN, NEW_GEN, 1)
            applied.append("1. use_llm=True (Qwen)")
        else:
            applied.append("1. WARN: не нашёл 'code_gen.generate(task_text)'")
    else:
        applied.append("1. use_llm=True уже есть")

    if "V4.7d: прогресс" not in src:
        if OLD_TOO in src:
            src = src.replace(OLD_TOO, NEW_TOO, 1)
            applied.append("2. too easy → knowledge_added++")
        else:
            applied.append("2. WARN: не нашёл 'Пропущено (too easy'")
    else:
        applied.append("2. too easy++ уже есть")

    for a in applied:
        print("  " + a)

    if any("WARN" in a for a in applied):
        print("\n⚠️ Часть патчей не применена. Пришли фрагменты.")
        return 2

    if not BAK.exists():
        shutil.copy2(SL, BAK)
        print(f"\nБэкап: {BAK}")

    SL.write_text(src, encoding="utf-8")
    print(f"\nOK: {SL} обновлён (V4.7d)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())