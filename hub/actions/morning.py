"""Morning routine: Home Assistant "sunrise" light scene, wait, then turn on a room's TV with the display app.
Settings: config "morning": {"room": "bedroom", "sunrise_minutes": 10}. Run it from a timer."""
import os, sys, time
sys.path.insert(0, os.path.join(os.environ.get("HUB_BASE", "/srv/roku-ai-hub"), "bin"))
from hubutil import config, set_state, wake_tv, now_text
from roku_lights import scene

m = config().get("morning", {"room": "default", "sunrise_minutes": 10})
set_state("mode", "day")
print(scene("sunrise"))
time.sleep(int(m.get("sunrise_minutes", 10)) * 60)
print(wake_tv(m["room"]))
set_state("last_action", f"Good morning ({now_text()})")
