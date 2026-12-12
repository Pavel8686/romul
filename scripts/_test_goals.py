import sys
sys.path.insert(0, '.')
from scripts.chat import RomulChat
c = RomulChat()
print("=== /goals (пусто) ===")
c.handle_command("/goals")
print("=== /goals add ===")
c.handle_command("/goals add Улучшить confidence 2.0 до 0.9 --deadline 2026-12-01")
print("=== /goals list ===")
c.handle_command("/goals")
print("=== /goals stats ===")
c.handle_command("/goals stats")
