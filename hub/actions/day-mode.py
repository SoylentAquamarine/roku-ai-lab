"""TV button "Day mode": bright theme on the TVs, plus the Home Assistant "day-mode" light scene if set."""
import os, sys
sys.path.insert(0, os.path.join(os.environ.get("HUB_BASE", "/srv/roku-ai-hub"), "bin"))
from hubutil import set_state, ha_hook, now_text

set_state("mode", "day")
print(ha_hook("day-mode"))
set_state("last_action", f"Day mode at {now_text()}")
