"""TV button "All off": every light off. Uses the Home Assistant webhook lights-off when config.json has one, else the
Roku bulbs directly (roku_lights.py)."""
import os, sys
sys.path.insert(0, os.path.join(os.environ.get("HUB_BASE", "/srv/roku-ai-hub"), "bin"))
from hubutil import set_state, now_text
from roku_lights import scene

result = scene("lights-off")
print(result)
set_state("last_action", f"{result}, {now_text()}")
