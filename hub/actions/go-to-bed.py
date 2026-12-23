"""TV button "Go to bed": night theme on the TVs, then the Home Assistant "go-to-bed" routine
(config ha_webhooks.go-to-bed; in Home Assistant, make an automation triggered by that webhook that runs your
bedtime light routine). Without a webhook: the Roku bulbs go off (roku_lights.py)."""
import os, sys
sys.path.insert(0, os.path.join(os.environ.get("HUB_BASE", "/srv/roku-ai-hub"), "bin"))
from hubutil import set_state, now_text
from roku_lights import scene

set_state("mode", "night")
result = scene("go-to-bed")
print(result)
set_state("last_action", f"Good night, {now_text()}. {result}")
