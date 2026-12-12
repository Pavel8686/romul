"""Патч evolution_engine.py: заменить _run_pytest на Docker-sandbox."""
from pathlib import Path
src = Path(r"G:\Romul\scripts\evolution_engine.py")
txt = src.read_text(encoding="utf-8")

OLD = """    def _run_pytest(self, code: str, test_code: str, timeout: int = 60) -> tuple[bool, str]:
        try:
            with tempfile.TemporaryDirectory() as d:
                path = os.path.join(d, "test_code.py")
                with open(path, "w", encoding="utf-8") as f:
                    f.write(code + "\\n\\n" + test_code)
                r = subprocess.run(
                    [sys.executable, "-m", "pytest", path, "--tb=short", "-q"],
                    capture_output=True, text=True, timeout=timeout,
                    encoding="utf-8", errors="replace",
                )
                out = (r.stdout or "") + "\\n" + (r.stderr or "")
                return r.returncode == 0, out
        except subprocess.TimeoutExpired:
            return False, f"pytest timeout ({timeout}s)"
        except Exception as e:
            return False, f"pytest error: {e}\\n{traceback.format_exc()[:500]}"
"""

NEW = """    def _run_pytest(self, code: str, test_code: str, timeout: int = 60) -> tuple[bool, str]:
        # V5: Docker-sandbox для изоляции
        try:
            from scripts.sandbox_docker import run_in_docker
            result = run_in_docker(code, test_code, timeout=timeout)
            ok = result.get("ok", False)
            out = (result.get("stdout", "") or "") + "\\n" + (result.get("stderr", "") or "")
            return ok, out
        except Exception as e:
            # Fallback на локальный pytest, если Docker недоступен
            print(f"[EvolutionEngine] Docker-sandbox error: {e}, fallback на локальный pytest")
            try:
                with tempfile.TemporaryDirectory() as d:
                    path = os.path.join(d, "test_code.py")
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(code + "\\n\\n" + test_code)
                    r = subprocess.run(
                        [sys.executable, "-m", "pytest", path, "--tb=short", "-q", "--cache-clear"],
                        capture_output=True, text=True, timeout=timeout,
                        encoding="utf-8", errors="replace",
                    )
                    out = (r.stdout or "") + "\\n" + (r.stderr or "")
                    return r.returncode == 0, out
            except subprocess.TimeoutExpired:
                return False, f"pytest timeout ({timeout}s)"
            except Exception as e2:
                return False, f"pytest error: {e2}\\n{traceback.format_exc()[:500]}"
"""

if OLD in txt:
    txt = txt.replace(OLD, NEW, 1)
    src.write_text(txt, encoding="utf-8")
    print("FIX applied: _run_pytest -> Docker-sandbox")
    print(f"written: {src} ({src.stat().st_size} bytes)")
else:
    print("FIX SKIPPED: _run_pytest not found (возможно, уже заменён или изменён)")
