import sys
from pathlib import Path
sys.path.insert(0, str(Path("scripts").resolve()))
from self_learning import SelfLearningLoop

sl = SelfLearningLoop()
print("has retry_unknown:", hasattr(sl, "retry_unknown"))
r = sl.retry_unknown(limit=20)
print(f"\nResult: {r}")
