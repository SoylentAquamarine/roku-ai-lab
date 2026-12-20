"""TV control "Day / Night": switches to whichever mode isn't on now, by running day-mode.py or night-mode.py
(so the Home Assistant light scenes still fire)."""
import os, runpy

base = os.environ.get("HUB_BASE", "/srv/roku-ai-hub")
try:
    mode = open(os.path.join(base, "state", "mode"), encoding="utf-8").read().strip()
except OSError:
    mode = "day"
nxt = "night-mode.py" if mode == "day" else "day-mode.py"
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), nxt), run_name="__main__")
