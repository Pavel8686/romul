"""Romul autonomous learning loop.
Цикл: preflight -> evolve finance -> evolve coding -> retry_failed -> отчёт.
Остановка: создать файл data/STOP_AUTOLEARN.
"""
import argparse
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
DATA = ROOT / "data"
LOGS = ROOT / "logs"
LOGS.mkdir(parents=True, exist_ok=True)
DATA.mkdir(parents=True, exist_ok=True)
STOP = DATA / "STOP_AUTOLEARN"
JOURNAL = ROOT / "romul_journal.md"
REPORT = DATA / "auto_learn_report.json"


def log(m):
    print("[%s] %s" % (datetime.now().strftime("%H:%M:%S"), m), flush=True)


def ollama_ok():
    try:
        import requests
        return requests.get("http://localhost:11434/api/tags",
                            timeout=10).status_code == 200
    except Exception:
        return False


def docker_ok():
    try:
        r = subprocess.run(["docker", "images", "-q", "romul-sandbox:latest"],
                           capture_output=True, text=True, timeout=30)
        return bool((r.stdout or "").strip())
    except Exception:
        return False


def tree_stats(cat):
    p = DATA / "knowledge_tree" / (cat + ".json")
    if not p.exists():
        return {"nodes": 0, "verified": 0, "failed": 0}
    t = json.loads(p.read_text(encoding="utf-8-sig"))
    return {"nodes": len(t.get("nodes", {})),
            "verified": len(t.get("verified", [])),
            "failed": len(t.get("failed", []))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cycles", type=int, default=3)
    ap.add_argument("--sleep", type=int, default=60)
    ap.add_argument("--max-minutes", type=int, default=180)
    ap.add_argument("--coding-gen", type=int, default=2)
    ap.add_argument("--coding-pop", type=int, default=3)
    ap.add_argument("--finance-gen", type=int, default=2)
    ap.add_argument("--finance-pop", type=int, default=4)
    ap.add_argument("--no-coding", action="store_true")
    ap.add_argument("--no-finance", action="store_true")
    ap.add_argument("--market-gen", type=int, default=2)
    ap.add_argument("--market-pop", type=int, default=3)
    ap.add_argument("--no-market", action="store_true")
    ap.add_argument("--retry", action="store_true")
    a = ap.parse_args()

    log("=== ROMUL AUTO-LEARN START ===")
    log("ROOT=%s cycles=%d" % (ROOT, a.cycles))
    if STOP.exists():
        STOP.unlink()
        log("removed stale STOP flag")

    from scripts.evolution_engine import EvolutionEngine
    from scripts.replay_buffer import ReplayBuffer
    from scripts.request_queue import RequestQueue

    e = EvolutionEngine()
    t_start = time.time()
    cycles = []

    for c in range(1, a.cycles + 1):
        if STOP.exists():
            log("STOP flag found — выход")
            break
        if (time.time() - t_start) / 60.0 > a.max_minutes:
            log("max-minutes exceeded — выход")
            break
        log("--- cycle %d/%d ---" % (c, a.cycles))
        if not ollama_ok():
            log("Ollama недоступна — пропускаю цикл")
            time.sleep(a.sleep)
            continue
        have_docker = docker_ok()
        if not have_docker:
            log("Docker-образ не найден — coding пропущен (fail-closed)")
        rec = {"cycle": c, "ts": datetime.now().isoformat(),
               "docker": have_docker}

        if not a.no_finance:
            t0 = time.time()
            try:
                r = e.evolve_branch(category="finance",
                                    generations=a.finance_gen,
                                    population_size=a.finance_pop, top_n=2)
                rec["finance"] = r
                log("finance: verified=%s failed=%s (%.0fs)"
                    % (r.get("verified"), r.get("failed"), time.time() - t0))
            except Exception as ex:
                rec["finance_error"] = "%s: %s" % (type(ex).__name__, ex)
                log("finance ERROR: %s" % ex)

        if not a.no_coding and have_docker:
            t0 = time.time()
            try:
                r = e.evolve_branch(category="coding",
                                    generations=a.coding_gen,
                                    population_size=a.coding_pop, top_n=2)
                rec["coding"] = r
                log("coding: verified=%s failed=%s (%.0fs)"
                    % (r.get("verified"), r.get("failed"), time.time() - t0))
            except Exception as ex:
                rec["coding_error"] = "%s: %s" % (type(ex).__name__, ex)
                log("coding ERROR: %s" % ex)

        if not a.no_market and have_docker:
            t0 = time.time()
            try:
                r = e.evolve_branch(category="market",
                                    generations=a.market_gen,
                                    population_size=a.market_pop, top_n=2)
                rec["market"] = r
                log("market: verified=%s failed=%s (%.0fs)"
                    % (r.get("verified"), r.get("failed"), time.time() - t0))
            except Exception as ex:
                rec["market_error"] = "%s: %s" % (type(ex).__name__, ex)
                log("market ERROR: %s" % ex)

        if a.retry:
            for cat in ["coding", "finance", "market"]:
                try:
                    rr = e.retry_failed(cat)
                    rec["retry_" + cat] = rr
                    log("retry %s: %s" % (cat, rr))
                except Exception as ex:
                    log("retry %s ERROR: %s" % (cat, ex))

        rb = ReplayBuffer().stats()
        try:
            rq = RequestQueue().stats().get("total", 0)
        except Exception:
            rq = -1
        rec["replay"] = rb
        rec["request_queue"] = rq
        rec["tree_coding"] = tree_stats("coding")
        rec["tree_finance"] = tree_stats("finance")
        cycles.append(rec)

        items = ReplayBuffer().items
        cod = [x for x in items
               if x.get("category") == "coding" and x.get("source") == "evolution"]
        if cod:
            last = cod[-1]
            log("coding trace check: code=%d chars, answer=%d chars, verified=%s"
                % (len(last.get("code", "")), len(last.get("answer", "")),
                   last.get("verified")))

        REPORT.write_text(json.dumps(
            {"started": datetime.fromtimestamp(t_start).isoformat(),
             "cycles": cycles}, ensure_ascii=False, indent=2), encoding="utf-8")

        with JOURNAL.open("a", encoding="utf-8") as f:
            f.write("\n\n## AUTO-LEARN cycle %d — %s\n"
                    % (c, datetime.now().strftime("%Y-%m-%d %H:%M")))
            f.write("- finance: %s\n" % json.dumps(
                rec.get("finance", rec.get("finance_error", "skip")),
                ensure_ascii=False))
            f.write("- coding: %s\n" % json.dumps(
                rec.get("coding", rec.get("coding_error", "skip")),
                ensure_ascii=False))
            f.write("- replay: %s\n" % json.dumps(rb, ensure_ascii=False))
            f.write("- tree coding: %s\n" % json.dumps(rec["tree_coding"]))
            f.write("- tree finance: %s\n" % json.dumps(rec["tree_finance"]))
            f.write("- request_queue: %s\n" % rq)

        log("replay=%s tree_coding=%s tree_finance=%s"
            % (rb, rec["tree_coding"], rec["tree_finance"]))
        if c < a.cycles and not STOP.exists():
            log("sleep %ds" % a.sleep)
            time.sleep(a.sleep)

    log("=== AUTO-LEARN DONE: %d cycles, %.1f min ==="
        % (len(cycles), (time.time() - t_start) / 60.0))
    log("report: %s" % REPORT)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log("interrupted by user")
