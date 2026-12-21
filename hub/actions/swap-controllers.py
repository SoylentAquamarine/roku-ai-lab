"""TV button "Swap controllers": swaps player 1 and player 2 on a Batocera game box by running
/userdata/system/bin/swap-controllers there over SSH (see hub/batocera/). The Batocera menu restarts;
a running game is never closed (the box refuses and the TV says to close the game first).
config.json: "batocera": {"host": "root@BATOCERA_IP"}. The hub's user needs an SSH key the box accepts.
State: state/controllers holds the first word of player 1's pad name, lowercased (e.g. "xbox"), so a
button can show it: "state_file": "<HUB_BASE>/state/controllers", "labels": {"xbox": "P1: Xbox"}."""
import json, os, subprocess, sys
BASE = os.environ.get("HUB_BASE", "/srv/roku-ai-hub")
sys.path.insert(0, os.path.join(BASE, "bin"))
from hubutil import set_state, now_text

try:
    host = json.load(open(os.path.join(BASE, "config.json"), encoding="utf-8"))["batocera"]["host"]
except Exception:
    set_state("last_action", 'Swap controllers: set "batocera": {"host": ...} in config.json'); sys.exit(1)
ssh = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "-o", "StrictHostKeyChecking=accept-new", host]
try:
    r = subprocess.run(ssh + ["/userdata/system/bin/swap-controllers"], capture_output=True, text=True,
                       timeout=60, stdin=subprocess.DEVNULL)
    out = (r.stdout.strip().splitlines() or [""])[-1]
except Exception as e:
    set_state("last_action", f"Couldn't reach the Batocera box ({e})"); sys.exit(1)
if out == "game-running":
    set_state("last_action", "Close the game first, then press Swap controllers")
elif out == "no-player-2":
    set_state("last_action", "Set Player 1 and Player 2 once in Batocera's controller settings")
elif r.returncode == 0 and out:
    set_state("controllers", out.split()[0].lower())
    set_state("last_action", f"Player 1 is now: {out}, {now_text()}")
else:
    set_state("last_action", "Swapping controllers failed")
print(out)
