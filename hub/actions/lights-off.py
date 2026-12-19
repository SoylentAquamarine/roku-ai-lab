"""TV button: sends the Home Assistant light scene "lights-off" (config ha_webhooks.lights-off). Says so when it isn't set up yet."""
import os, sys
sys.path.insert(0, os.path.join(os.environ.get("HUB_BASE", "/srv/roku-ai-hub"), "bin"))
from hubutil import set_state, ha_hook, now_text

result = ha_hook("lights-off")
print(result)
set_state("last_action", ("All lights off at " + now_text()) if "sent" in result else result)
