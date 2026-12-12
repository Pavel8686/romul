import sys
from pathlib import Path
sys.path.insert(0, str(Path("scripts").resolve()))

from chat import RomulChat
from scheduler import Scheduler

c = RomulChat()
c.scheduler = Scheduler()
c.scheduler.add_job("check_goals", 86400, c.goals.check_daily)
jobs = c.scheduler.list_jobs()
print("jobs:", jobs)
for name, interval in jobs:
    print(f"  {name}: {interval} сек")
