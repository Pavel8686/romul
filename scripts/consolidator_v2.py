"""Consolidator v2 — «сон» Romul.

На CPU: temp → replay_buffer → отчёт.
На GPU (потом): + EWC + обучение весов.
"""
import sys
import json
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.replay_buffer import ReplayBuffer


class ConsolidatorV2:
    def __init__(self, root="G:/Romul"):
        self.root = Path(root)
        self.replay = ReplayBuffer(self.root / "data" / "replay_buffer.jsonl")
        self.temp_dir = self.root / "data" / "temp_adapters"
        self.temp_dir.mkdir(parents=True, exist_ok=True)

    def sleep_cycle(self):
        report = {
            "ts": time.time(),
            "temps_consolidated": 0,
            "items_added": 0,
            "errors": [],
        }
        for temp_file in self.temp_dir.glob("*.jsonl"):
            category = temp_file.stem.split("_")[0]
            try:
                with temp_file.open("r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if not line:
                            continue
                        item = json.loads(line)
                        self.replay.add({
                            "task": item.get("task", ""),
                            "code": item.get("answer", ""),
                            "category": category,
                            "timestamp": item.get("ts", time.time()),
                        })
                        report["items_added"] += 1
                temp_file.unlink()
                report["temps_consolidated"] += 1
            except Exception as e:
                report["errors"].append(f"{temp_file.name}: {e}")
        report["replay_stats"] = self.replay.stats()
        self._save_report(report)
        return report

    def _save_report(self, report):
        report_dir = self.root / "data" / "sleep_reports"
        report_dir.mkdir(parents=True, exist_ok=True)
        path = report_dir / f"sleep_{int(report['ts'])}.json"
        path.write_text(
            json.dumps(report, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


if __name__ == "__main__":
    c = ConsolidatorV2()
    print("Sleep cycle:", c.sleep_cycle())