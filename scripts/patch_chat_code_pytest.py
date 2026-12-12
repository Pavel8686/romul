"""V4.4: chat.py — /code --test: pytest вместо sandbox.
Идемпотентно. Бэкап: scripts/chat.py.bak.v44
"""
import shutil
from pathlib import Path

CHAT = Path("scripts/chat.py")
BAK = Path("scripts/chat.py.bak.v44")

OLD = '''            if code:
                print(f"\\n{code}")
                print(f"  [method={method}, valid={valid}]")
                if use_test:
                    try:
                        from sandbox import run as sandbox_run
                        r = sandbox_run(code, test_call=None, timeout=5)
                        if r["ok"]:
                            out = r["stdout"] or "(no output)"
                            print(f"  [test: OK — {out} ({r['elapsed']}s)]")
                        else:
                            err = r["error"] or r["stderr"] or "unknown"
                            print(f"  [test: FAIL — {err[:200]} ({r['elapsed']}s)]")
                    except Exception as e:
                        print(f"  [test: ERROR — {type(e).__name__}: {e}]")
'''

NEW = '''            if code:
                print(f"\\n{code}")
                print(f"  [method={method}, valid={valid}]")
                if use_test:
                    # V4.4: pytest через TestGenerator
                    try:
                        import subprocess, sys, tempfile
                        from pathlib import Path as _P
                        from test_generator import TestGenerator as _TG
                        tg = _TG(self.root)
                        tests = tg.generate(code, task)
                        if not tests:
                            print(f"  [pytest: SKIP — TestGenerator пуст]")
                        else:
                            with tempfile.TemporaryDirectory() as td:
                                td_p = _P(td)
                                (td_p / "test_code.py").write_text(
                                    code + "\\n\\n" + tests, encoding="utf-8"
                                )
                                proc = subprocess.run(
                                    [sys.executable, "-m", "pytest", str(td_p), "-v", "--tb=short"],
                                    capture_output=True, text=True, timeout=30,
                                )
                                out = proc.stdout or proc.stderr or ""
                                # summary line
                                summary = [l for l in out.splitlines() if " passed" in l or " failed" in l or " error" in l]
                                summary = summary[-1] if summary else "(no summary)"
                                ok = proc.returncode == 0
                                print(f"  [pytest: {'OK' if ok else 'FAIL'} — {summary.strip()}]")
                    except Exception as e:
                        print(f"  [pytest: ERROR — {type(e).__name__}: {e}]")
'''


def main():
    if not CHAT.exists():
        print(f"FAIL: {CHAT} не найден")
        return 1
    src = CHAT.read_text(encoding="utf-8")
    if "V4.4: pytest через TestGenerator" in src:
        print("OK: V4.4 уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл V4.2.1 'sandbox_run' блок")
        print("Пришли: Get-Content .\\scripts\\chat.py | Select-Object -Skip 388 -First 20")
        return 2
    if not BAK.exists():
        shutil.copy2(CHAT, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    CHAT.write_text(src, encoding="utf-8")
    print(f"OK: {CHAT} обновлён (/code --test → pytest)")
    print("Проверка: python -m py_compile .\\scripts\\chat.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())