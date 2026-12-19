"""Small helpers shared by the hub's actions (actions/*.py)."""
import json, os, time, urllib.parse, urllib.request

BASE = os.environ.get("HUB_BASE", "/srv/roku-ai-hub")
STATE = os.path.join(BASE, "state")


def config():
    return json.load(open(os.path.join(BASE, "config.json"), encoding="utf-8"))


def set_state(name, value):
    os.makedirs(STATE, exist_ok=True)
    with open(os.path.join(STATE, name), "w", encoding="utf-8") as f:
        f.write(value)


def now_text():
    return time.strftime("%I:%M %p").lstrip("0")


def ha_hook(name):
    """Fire a Home Assistant webhook from config "ha_webhooks" (light scenes etc.). Empty = not set up."""
    url = config().get("ha_webhooks", {}).get(name, "")
    if not url:
        return f"Lights: not connected yet ({name})"
    try:
        urllib.request.urlopen(urllib.request.Request(url, data=b"{}", method="POST",
                               headers={"Content-Type": "application/json"}), timeout=10)
        return f"Lights: {name} sent to Home Assistant"
    except Exception as e:
        return f"Lights: Home Assistant didn't answer ({e})"


def wake_tv(room):
    """Turn on a room's Roku (config "rokus") and open the display app on that room's screen."""
    cfg = config()
    ip = cfg.get("rokus", {}).get(room, "")
    if not ip:
        raise SystemExit(f"No Roku address set for {room} in config.json")
    ecp = f"http://{ip}:8060"
    post = lambda path: urllib.request.urlopen(urllib.request.Request(ecp + path, data=b"", method="POST"), timeout=8)
    post("/keypress/PowerOn")
    time.sleep(8)
    post("/launch/dev?" + urllib.parse.urlencode({"server": cfg["hub_url"], "screen": room}))
    return f"{room} TV on"
