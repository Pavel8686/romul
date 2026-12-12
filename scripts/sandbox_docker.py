"""Docker-based sandbox для безопасного запуска Python-кода и pytest (Windows-safe)."""
import subprocess
import tempfile
import time
from pathlib import Path

def run_in_docker(code: str, test_code: str, timeout: int = 60) -> dict:
    if not code or not code.strip():
        return {"ok": False, "stdout": "", "stderr": "", "error": "empty code", "elapsed": 0.0}
    
    # Создаем временный файл
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False, encoding="utf-8") as f:
        f.write(code + "\n\n" + test_code)
        temp_path = Path(f.name)
    
    # Монтируем ПАПКУ, а не отдельный файл (это надежнее на Windows)
    temp_dir = str(temp_path.parent)
    file_name = temp_path.name
    
    t0 = time.time()
    try:
        cmd = [
            "docker", "run",
            "--network", "none",          # Без доступа к сети
            "--memory", "1g",             # Лимит памяти 1 ГБ
            "--cpus", "2",                # Лимит CPU 2 ядра
            # "--read-only" УБРАН: pytest нуждается в записи кэша/временных файлов
            "--rm",                       # Удалить контейнер после завершения
            "-v", f"{temp_dir}:/app:ro",  # Монтируем папку в /app только для чтения
            "romul-sandbox:latest",
            f"/app/{file_name}",          # Запускаем pytest на конкретном файле
            "--tb=short",
            "-q",
            "-p", "no:cacheprovider",
        ]
        
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding="utf-8",
            errors="replace",
        )
        elapsed = round(time.time() - t0, 2)
        ok = proc.returncode == 0
        
        full_output = (proc.stdout or "") + "\n" + (proc.stderr or "")
        
        return {
            "ok": ok,
            "stdout": (proc.stdout or "").strip(),
            "stderr": (proc.stderr or "").strip(),
            "error": None if ok else full_output.strip()[:1000],
            "elapsed": elapsed,
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "stdout": "", "stderr": "", "error": f"timeout ({timeout}s)", "elapsed": float(timeout)}
    except Exception as e:
        return {"ok": False, "stdout": "", "stderr": "", "error": f"{type(e).__name__}: {e}", "elapsed": round(time.time() - t0, 2)}
    finally:
        try:
            temp_path.unlink(missing_ok=True)
        except Exception:
            pass

if __name__ == "__main__":
    print("=== Тест 1: корректный код ===")
    code1 = "def add(a, b):\n    return a + b\n"
    test1 = "def test_add():\n    assert add(2, 3) == 5\n"
    r1 = run_in_docker(code1, test1)
    print(f"ok={r1['ok']}, elapsed={r1['elapsed']}s")
    if not r1['ok']:
        print(f"ERROR:\n{r1['error']}")
    else:
        print(f"STDOUT: {r1['stdout'][:100]}")
    
    print("\n=== Тест 2: неверный код ===")
    code2 = "def add(a, b):\n    return a - b\n"
    test2 = "def test_add():\n    assert add(2, 3) == 5\n"
    r2 = run_in_docker(code2, test2)
    print(f"ok={r2['ok']}")
    if not r2['ok']:
        print(f"ERROR (ожидаемо):\n{r2['error'][:300]}")
