"""V4.5: chat.py — /code --review (CodeReviewer).
Идемпотентно. Бэкап: scripts/chat.py.bak.v45
"""
import shutil
from pathlib import Path

CHAT = Path("scripts/chat.py")
BAK = Path("scripts/chat.py.bak.v45")

# 1. Флаг --review (после --test)
OLD_FLAG = '''            use_test = False
            if args and args[0] == "--test":
                use_test = True
                args = args[1:]
'''
NEW_FLAG = '''            use_test = False
            use_review = False
            if args and args[0] in ("--test", "--review"):
                if args[0] == "--test":
                    use_test = True
                else:
                    use_review = True
                args = args[1:]
'''

# 2. После print method=... — добавить review
OLD_AFTER = '''            if code:
                print(f"\\n{code}")
                print(f"  [method={method}, valid={valid}]")
                if use_test:
'''

NEW_AFTER = '''            if code:
                print(f"\\n{code}")
                print(f"  [method={method}, valid={valid}]")
                if use_review:
                    # V4.5: CodeReviewer
                    try:
                        from code_reviewer import CodeReviewer as _CR
                        cr = _CR(self.root)
                        print(cr.format_review(cr.review(code)))
                    except Exception as e:
                        print(f"  [review: ERROR — {type(e).__name__}: {e}]")
                if use_test:
'''


def main():
    if not CHAT.exists():
        print(f"FAIL: {CHAT} не найден")
        return 1
    src = CHAT.read_text(encoding="utf-8")

    if "V4.5: CodeReviewer" in src:
        print("OK: V4.5 уже применён")
        return 0

    if not BAK.exists():
        shutil.copy2(CHAT, BAK)
        print(f"Бэкап: {BAK}")

    if OLD_FLAG not in src:
        print("FAIL: не нашёл 'use_test = False'")
        return 2
    src = src.replace(OLD_FLAG, NEW_FLAG, 1)

    if OLD_AFTER not in src:
        print("FAIL: не нашёл 'if code: print... if use_test'")
        return 3
    src = src.replace(OLD_AFTER, NEW_AFTER, 1)

    CHAT.write_text(src, encoding="utf-8")
    print(f"OK: {CHAT} обновлён (/code --review)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())