"""TV button: sends the Home Assistant light scene "lights-dim" (config ha_webhooks.lights-dim). Says so when it isn't set up yet."""
import os, sys
sys.path.insert(0, os.path.join(os.environ.get("HUB_BASE", "/srv/roku-ai-hub"), "bin"))
from hubutil import set_state, ha_hook, now_text

result = ha_hook("lights-dim")
print(result)
set_state("last_action", ("Lights dimmed at " + now_text()) if "sent" in result else result)
