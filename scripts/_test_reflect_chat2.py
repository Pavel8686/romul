import sys
sys.path.insert(0, '.')
from scripts.chat import RomulChat
c = RomulChat()
print("=== /reflect несуществующий термин xyz123 ===")
c.handle_command("/reflect несуществующий термин xyz123")
