"""TV button "Dim": every light warm and at 25%. Uses the Home Assistant webhook lights-dim when config.json has one, else the
Roku bulbs directly (roku_lights.py)."""
import os, sys
sys.path.insert(0, os.path.join(os.environ.get("HUB_BASE", "/srv/roku-ai-hub"), "bin"))
from hubutil import set_state, now_text
from roku_lights import scene

result = scene("lights-dim")
print(result)
set_state("last_action", f"{result}, {now_text()}")
