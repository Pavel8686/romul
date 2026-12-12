import sys
sys.path.insert(0, '.')
from scripts.chat import RomulChat
c = RomulChat()
print("=== /reflect Что такое RSI? ===")
c.handle_command("/reflect Что такое RSI?")
