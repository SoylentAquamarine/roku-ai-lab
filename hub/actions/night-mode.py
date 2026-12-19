"""TV button "Night mode": dim red theme on the TVs, plus the Home Assistant "night-mode" light scene if set."""
import os, sys
sys.path.insert(0, os.path.join(os.environ.get("HUB_BASE", "/srv/roku-ai-hub"), "bin"))
from hubutil import set_state, ha_hook, now_text

set_state("mode", "night")
print(ha_hook("night-mode"))
set_state("last_action", f"Night mode at {now_text()}")
