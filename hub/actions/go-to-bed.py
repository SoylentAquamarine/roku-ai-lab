"""TV button "Go to bed": night theme on the TVs, then the Home Assistant "go-to-bed" routine
(config ha_webhooks.go-to-bed; in Home Assistant, make an automation triggered by that webhook that runs your
bedtime light routine). Says so when it isn't set up yet."""
import os, sys
sys.path.insert(0, os.path.join(os.environ.get("HUB_BASE", "/srv/roku-ai-hub"), "bin"))
from hubutil import set_state, ha_hook, now_text

set_state("mode", "night")
result = ha_hook("go-to-bed")
print(result)
set_state("last_action", f"Good night ({now_text()})" if "sent" in result else "Night mode on. " + result)
