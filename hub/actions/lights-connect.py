"""TV button "I'm signed in" on the Lights page: after the owner signed in to my.roku.com in the TV's web browser, the
browser service keeps that login for the lights (browser_service.py, "lightslogin"). The login never passes through
here, a chat or a log."""
import json, os, sys, urllib.error, urllib.request
sys.path.insert(0, os.path.join(os.environ.get("HUB_BASE", "/srv/roku-ai-hub"), "bin"))
from hubutil import set_state
from roku_lights import command

url = f"http://127.0.0.1:{os.environ.get('BROWSER_PORT', '8091')}/api/browser/lightslogin"
try:
    with urllib.request.urlopen(urllib.request.Request(url, data=b"{}", method="POST",
                                headers={"Content-Type": "application/json"}), timeout=40) as r:
        text = json.load(r)["text"]
    if text == "ok":
        s = command("status")
        text = f"Lights connected: {s['text']}" if s["ok"] else s["text"]
except (OSError, ValueError, KeyError):
    text = "The TV's web browser isn't answering. Try step 1 again"
print(text)
set_state("last_action", text)
