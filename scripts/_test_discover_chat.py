import sys
from pathlib import Path
sys.path.insert(0, str(Path("scripts").resolve()))
from chat import RomulChat
c = RomulChat()
c.handle_command("/discover Ключевая ставка")
