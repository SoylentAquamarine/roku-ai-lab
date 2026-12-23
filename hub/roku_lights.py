#!/usr/bin/env python3
"""Roku Smart Home bulbs and plugs for the hub, through the unofficial roku-smarthome client (docs/roku-smart-bulbs.md).

The hub's own scripts run with the system Python, the client lives in the hub's venv, so this file is both:
  imported (standard library only)     scene(name), command(...), menus(...) for the actions and update_status.py
  run with the venv's Python           roku_lights.py <all-on|all-off|dim|sunrise|status> or one <key> <what>
                                       prints one line of JSON: {"ok", "text", "error"}
Last known devices: state/lights.json (names, power, brightness; nothing secret). The login is the client's own
file, ~/.config/roku-smarthome/cookies.json: treat it like a password.
A Home Assistant webhook (config ha_webhooks.<name>) wins over the bulbs when it's set.
"""
import hashlib, json, os, re, subprocess, sys, time

BASE = os.environ.get("HUB_BASE", "/srv/roku-ai-hub")
STATE = os.path.join(BASE, "state")
CACHE = os.path.join(STATE, "lights.json")
TOKEN = os.path.join(STATE, "lights-last-command")      # a newer command stops a sunrise that's still running
LOGIN = os.path.expanduser(os.environ.get("ROKU_SMARTHOME_COOKIES") or "~/.config/roku-smarthome/cookies.json")
SIGN_IN = "Lights need a sign-in: open Lights, then Connect the lights"
WHAT = {"on": "On", "off": "Off", "100": "100%", "60": "60%", "30": "30%", "10": "10%",
        "warm": "Warm white", "cool": "Daylight"}


def venv_python():
    for p in (os.environ.get("HUB_LIGHTS_PYTHON", ""), os.path.join(BASE, "venv", "bin", "python"),
              os.path.join(BASE, "venv", "Scripts", "python.exe")):
        if p and os.path.exists(p):
            return p
    return sys.executable


def command(*args, timeout=50):
    """Run one command with the venv's Python. Returns {"ok", "text", "error"}."""
    try:
        r = subprocess.run([venv_python(), os.path.abspath(__file__), *args], capture_output=True, text=True,
                           timeout=timeout, stdin=subprocess.DEVNULL)
        return json.loads(r.stdout.strip().splitlines()[-1])
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "timeout", "text": "The lights didn't answer in time"}
    except (OSError, ValueError, IndexError):
        return {"ok": False, "error": "client", "text": "The light control program isn't working on the hub"}


SCENES = {"lights-on": "all-on", "lights-off": "all-off", "lights-dim": "dim", "lights-sunrise": "sunrise",
          "sunrise": "sunrise", "go-to-bed": "all-off"}


def scene(name):
    """A light button: the Home Assistant webhook if one is set, else the Roku bulbs. Returns the TV's message."""
    from hubutil import config, ha_hook
    if config().get("ha_webhooks", {}).get(name):
        return ha_hook(name)
    return command(SCENES[name])["text"]


# ---------- the TV's pages ----------

def cached():
    try:
        return json.load(open(CACHE, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def menus(menu, quick=False):
    """({"lights": the Lights page with a tile per device, "light-<key>": a page per device}) for update_status.py.
    menu is the Lights page from config.json. Asks Roku for news every 5 minutes at most."""
    menu = dict(menu, buttons=[b for b in menu.get("buttons", []) if b.get("id") != "lights-connect"])
    signed_in = os.path.exists(LOGIN)
    c = cached()
    if signed_in and not quick and time.time() - c.get("asked", 0) > 300:
        command("status", timeout=30)
        c = cached()
    if not signed_in or c.get("error") == "login":
        menu["message"] = "Sign in to Roku once, then these buttons work: here, or on the hub's setup page from a computer."
        menu["buttons"] = [
            {"id": "browser:https://my.roku.com/smarthome", "label": "Connect the lights, step 1",
             "detail": "Sign in to your Roku account", "color": "warn"},
            {"id": "lights-connect", "label": "Step 2: I'm signed in", "detail": "Then come back and press this", "color": "warn"},
        ] + menu["buttons"]
        return {"lights": menu}
    menu["message"] = c.get("problem", "")
    out = {"lights": menu}
    for d in c.get("devices", []):
        if not d["online"]:
            text, color = "Offline", "bad"
        elif d["power"] == "on":
            text, color = "On" + (f"  ·  {d['level']}%" if d["level"] is not None else ""), "ok"
        else:
            text, color = "Off", ""
        menu["buttons"].append({"id": f"menu:light-{d['key']}", "label": d["name"], "detail": text, "color": color})
        what = ["on", "off"] + (["100", "60", "30", "10"] if d["dims"] else []) + (["warm", "cool"] if d["white"] else [])
        out[f"light-{d['key']}"] = {"title": f"{d['name']}  ·  {text}",
                                    "buttons": [{"id": f"light-{d['key']}-{w}", "label": WHAT[w]} for w in what]}
    return out


# ---------- below: runs in the venv, talks to Roku ----------

def save(data):
    os.makedirs(STATE, exist_ok=True)
    with open(CACHE + ".tmp", "w", encoding="utf-8") as f:
        json.dump(dict(data, asked=int(time.time())), f, ensure_ascii=False)
    os.replace(CACHE + ".tmp", CACHE)


def is_light(d):
    return bool(d.supported_commands & {"brightness", "color"}) or bool(re.search("bulb|light|lamp", d.type, re.I))


def remember(devices):
    out = []
    for d in devices:
        if "power" in d.supported_commands:             # not cameras
            out.append({"key": hashlib.sha1(d.id.encode()).hexdigest()[:8], "name": d.name or "Light", "light": is_light(d),
                        "power": d.power, "online": d.online is not False, "level": d.brightness,
                        "dims": "brightness" in d.supported_commands, "white": "color" in d.supported_commands})
    save({"devices": sorted(out, key=lambda x: (not x["light"], x["name"].lower()))})


def each(devices, fn):
    """Do fn(device) on all at once. Returns how many worked; raises the error if none did."""
    from concurrent.futures import ThreadPoolExecutor
    def one(d):
        try:
            fn(d)
        except Exception as e:
            return e
    with ThreadPoolExecutor(max_workers=8) as pool:
        bad = [e for e in pool.map(one, devices) if e]
    if devices and len(bad) == len(devices):
        raise bad[0]
    return len(devices) - len(bad)


def level(d, percent, kelvin=None):
    if percent and not d.is_on:
        d.turn_on()
    if kelvin and "color" in d.supported_commands:
        d.set_color_temp(kelvin)
    if "brightness" in d.supported_commands:
        d.set_brightness(percent)


def sunrise(rk, token, minutes, sleep=time.sleep):
    """From faint and warm to full daylight, in 20 steps. Stops when anyone presses another light button."""
    for i in range(1, 21):
        if open(TOKEN).read() != token:
            return
        lamps = [d for d in rk.devices() if is_light(d) and d.online is not False]
        if i > 1 and not any(d.is_on for d in lamps):
            return                                      # someone switched them off elsewhere
        each(lamps, lambda d: level(d, max(1, i * 5), 2700 + (i - 1) * 100))
        sleep(minutes * 3)
    remember(rk.devices())


def perform(rk, args):
    devices = rk.devices()
    if args[0] == "status":
        remember(devices)
        return f"{len(cached()['devices'])} devices"
    token = f"{time.time()} {os.getpid()}"
    os.makedirs(STATE, exist_ok=True)
    with open(TOKEN, "w") as f:
        f.write(token)
    if args[0] == "one":
        key, what = args[1], args[2]
        d = next((d for d in devices if hashlib.sha1(d.id.encode()).hexdigest()[:8] == key), None)
        if d is None:
            return "That light isn't on the account any more"
        if what in ("on", "off"):
            d.turn_on() if what == "on" else d.turn_off()
        elif what in ("warm", "cool"):
            if not d.is_on:
                d.turn_on()
            d.set_color_temp(2700 if what == "warm" else 5000)
        else:
            level(d, int(what))
        text = f"{d.name}: {WHAT[what].lower()}"
        remember(devices)                               # the objects already hold the new state
        return text
    lamps = [d for d in devices if is_light(d) and d.online is not False]
    if not lamps:
        return "No lights are online on your Roku account"
    if args[0] == "sunrise":
        subprocess.Popen([sys.executable, os.path.abspath(__file__), "sunrise-steps", token],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return "Sunrise started"
    fn = {"all-on": lambda d: level(d, 100), "all-off": lambda d: d.turn_off(), "dim": lambda d: level(d, 25, 2700)}[args[0]]
    n = each(lamps, fn)
    remember(devices)
    word = {"all-on": "on", "all-off": "off", "dim": "dimmed"}[args[0]]
    return f"All lights {word}" if n == len(lamps) else f"{n} of {len(lamps)} lights {word}"


def main(args):
    try:
        import roku_smarthome as r
    except ImportError:
        return {"ok": False, "error": "client", "text": "The hub needs the roku-smarthome program (see docs/roku-smart-bulbs.md)"}
    if not os.path.exists(LOGIN):
        return {"ok": False, "error": "login", "text": SIGN_IN}
    rk = r.RokuSmartHome()
    try:
        if args[0] == "sunrise-steps":
            cfg = json.load(open(os.path.join(BASE, "config.json"), encoding="utf-8"))
            sunrise(rk, args[1], float(cfg.get("morning", {}).get("sunrise_minutes", 10)))
            return {"ok": True, "text": ""}
        return {"ok": True, "text": perform(rk, args)}
    except r.SessionExpired:
        save({"error": "login", "devices": []})
        return {"ok": False, "error": "login", "text": SIGN_IN}
    except r.RokuUnavailable:
        save({"devices": cached().get("devices", []), "problem": "Roku's light service isn't answering right now"})
        return {"ok": False, "error": "roku", "text": "Roku's light service isn't answering. Try again"}
    except r.CommandFailed:
        return {"ok": False, "error": "roku", "text": "Roku couldn't change that light"}
    except r.UnsupportedCommand:
        return {"ok": False, "error": "roku", "text": "That light can't do that"}
    finally:
        rk.close()


if __name__ == "__main__":
    ok_args = len(sys.argv) > 1 and (sys.argv[1] in ("status", "all-on", "all-off", "dim", "sunrise")
                                     or sys.argv[1] == "sunrise-steps" and len(sys.argv) == 3
                                     or sys.argv[1] == "one" and len(sys.argv) == 4 and sys.argv[3] in WHAT)
    if not ok_args:
        raise SystemExit(__doc__)
    print(json.dumps(main(sys.argv[1:])))
