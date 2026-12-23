"""One light, from its page on the TV. The hub runs this for every action id "light-<key>-<what>"
(what: on, off, 100, 60, 30, 10, warm, cool) and passes the id as the first argument."""
import os, re, sys
sys.path.insert(0, os.path.join(os.environ.get("HUB_BASE", "/srv/roku-ai-hub"), "bin"))
from hubutil import set_state
from roku_lights import WHAT, command

m = re.match(r"^light-([0-9a-f]{8})-([a-z0-9]+)$", sys.argv[1] if len(sys.argv) > 1 else "")
if not m or m.group(2) not in WHAT:
    sys.exit("unknown light button")
r = command("one", m.group(1), m.group(2))
print(r["text"])
set_state("last_action", r["text"])
