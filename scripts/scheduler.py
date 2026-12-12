"""
scheduler.py
B9 + B15 — Scheduler. Контейнер finance. Версия Romul v2.0.

Фоновые задачи по расписанию.
"""

import sys
import threading
import time
from pathlib import Path
from datetime import datetime


class Scheduler:
    """Простой планировщик фоновых задач."""

    def __init__(self):
        self._jobs = []  # [(name, interval_sec, func, last_run)]
        self._running = False
        self._thread = None

    def add_job(self, name, interval_sec, func):
        """Добавляет задачу."""
        self._jobs.append({
            "name": name,
            "interval": interval_sec,
            "func": func,
            "last_run": 0,
        })
        print(f"  Job добавлен: {name} (каждые {interval_sec} сек)")

    def list_jobs(self):
        return [(j["name"], j["interval"]) for j in self._jobs]

    def _run_loop(self):
        """Основной цикл планировщика."""
        while self._running:
            now = time.time()
            for job in self._jobs:
                if now - job["last_run"] >= job["interval"]:
                    try:
                        print(f"[Scheduler] {datetime.now().strftime('%H:%M:%S')} "
                              f"Запуск: {job['name']}")
                        job["func"]()
                        job["last_run"] = now
                    except Exception as e:
                        print(f"[Scheduler] Ошибка в {job['name']}: {e}")
            time.sleep(1)

    def start(self):
        """Запускает планировщик в фоне."""
        if self._running:
            print("Scheduler уже запущен.")
            return
        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        print("Scheduler запущен (фоновый поток).")

    def stop(self):
        """Останавливает планировщик."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)
        print("Scheduler остановлен.")

    def run_once(self, name):
        """Выполняет задачу один раз (для теста)."""
        for job in self._jobs:
            if job["name"] == name:
                print(f"[Scheduler] Разовый запуск: {name}")
                job["func"]()
                return
        print(f"Job '{name}' не найден.")


if __name__ == "__main__":
    print("=" * 60)
    print("Тест Scheduler")
    print("=" * 60)
    print()

    sched = Scheduler()

    def job_a():
        print("  → Задача A выполнена")

    def job_b():
        print("  → Задача B выполнена")

    sched.add_job("job_a", 2, job_a)
    sched.add_job("job_b", 3, job_b)
    print()

    print("--- Разовый запуск ---")
    sched.run_once("job_a")
    print()

    print("--- Фоновый запуск на 7 секунд ---")
    sched.start()
    time.sleep(7)
    sched.stop()

    print()
    print("=" * 60)
    print("Scheduler работает.")
    print("=" * 60)