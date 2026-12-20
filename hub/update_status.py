#!/usr/bin/env python3
"""roku-ai-hub: builds the JSON screens the Roku display app shows.

Runs every minute (timer) and right after a button press. Writes, under <HUB_BASE>/www/roku/:
  <screen>.json        home screen for each TV in config "screens" (clock, weather, a few cards, home buttons)
  menu-<name>.json     one page per entry in config "menus" (e.g. a "Home network" page with status cards)
Button ids the TV app understands:
  <action>             POST /api/action/<action>         (scripts in actions/)
  menu:<name>          open menu-<name>.json; Back returns
  screen:<name>        full-screen detail page from <name>.json (e.g. screen:ups)
  preview:<site>       screenshot viewer for a configured website
  browser:             the remote web browser (browser:<url> opens that address)
Settings: <HUB_BASE>/config.json (see config.example.json).
"""
import json, os, shutil, time, urllib.request
from datetime import datetime

BASE = os.environ.get("HUB_BASE", "/srv/roku-ai-hub")
WWW = os.path.join(BASE, "www", "roku")
STATE = os.path.join(BASE, "state")
CFG = json.load(open(os.path.join(BASE, "config.json"), encoding="utf-8"))

WMO = {0: "Clear", 1: "Mostly clear", 2: "Partly cloudy", 3: "Cloudy", 45: "Fog", 48: "Freezing fog",
       51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle", 56: "Freezing drizzle", 57: "Freezing drizzle",
       61: "Light rain", 63: "Rain", 65: "Heavy rain", 66: "Freezing rain", 67: "Freezing rain",
       71: "Light snow", 73: "Snow", 75: "Heavy snow", 77: "Snow grains", 80: "Rain showers",
       81: "Rain showers", 82: "Heavy showers", 85: "Snow showers", 86: "Heavy snow showers",
       95: "Thunderstorms", 96: "Thunderstorms, hail", 99: "Thunderstorms, hail"}


def get_json(url, timeout=6):
    req = urllib.request.Request(url, headers={"User-Agent": "roku-ai-hub"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def weather():
    """Open-Meteo (free, no key). Cached for 10 minutes."""
    w = CFG.get("weather")
    if not w:
        return {"ok": False, "place": "", "now": "", "detail": ""}
    cache = os.path.join(STATE, "weather.json")
    try:
        if time.time() - os.path.getmtime(cache) < 600:
            return json.load(open(cache))
    except OSError:
        pass
    url = ("https://api.open-meteo.com/v1/forecast"
           f"?latitude={w['latitude']}&longitude={w['longitude']}"
           "&current=temperature_2m,apparent_temperature,weather_code,wind_speed_10m"
           "&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max"
           "&temperature_unit=fahrenheit&wind_speed_unit=mph&timezone=auto&forecast_days=1")
    try:
        d = get_json(url, timeout=8)
        c, day = d["current"], d["daily"]
        out = {"ok": True, "place": w["name"],
               "now": f"{round(c['temperature_2m'])}°F  {WMO.get(c['weather_code'], 'Weather')}",
               "detail": (f"Feels {round(c['apparent_temperature'])}°  ·  "
                          f"High {round(day['temperature_2m_max'][0])}° / Low {round(day['temperature_2m_min'][0])}°  ·  "
                          f"Rain {day['precipitation_probability_max'][0]}%  ·  Wind {round(c['wind_speed_10m'])} mph")}
    except Exception as e:
        out = {"ok": False, "place": w["name"], "now": "Weather unavailable", "detail": str(e)[:80]}
    json.dump(out, open(cache, "w"))
    return out


def site_up(host):
    try:
        req = urllib.request.Request(f"https://{host}/", method="HEAD", headers={"User-Agent": "roku-ai-hub"})
        with urllib.request.urlopen(req, timeout=6) as r:
            return 200 <= r.status < 400
    except Exception:
        return False


def ollama_models():
    try:
        return len(get_json("http://127.0.0.1:11434/api/tags", timeout=3).get("models", []))
    except Exception:
        return None


def uptime_text():
    try:
        secs = int(float(open("/proc/uptime").read().split()[0]))
    except OSError:  # Windows: no /proc
        import ctypes
        k = ctypes.windll.kernel32
        k.GetTickCount64.restype = ctypes.c_ulonglong
        secs = k.GetTickCount64() // 1000
    days = secs // 86400
    return f"up {days} days" if days else f"up {secs // 3600} hours"


def mem_free_gb():
    try:
        for line in open("/proc/meminfo"):
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 1048576
    except OSError:
        pass
    return None


def disk_free_gb():
    return shutil.disk_usage(BASE).free / 1e9


def checks():
    """Website and Ollama checks, run in parallel. With HUB_QUICK=1 (after a button press),
    reuse the last results so the TV updates right away."""
    cache = os.path.join(STATE, "checks.json")
    if os.environ.get("HUB_QUICK"):
        try:
            c = json.load(open(cache))
            return c["sites"], c["models"]
        except (OSError, ValueError, KeyError):
            pass
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = {h: pool.submit(site_up, h) for h in CFG.get("sites", [])}
        mfut = pool.submit(ollama_models)
        sites = {h: f.result() for h, f in futs.items()}
        models = mfut.result()
    json.dump({"sites": sites, "models": models}, open(cache, "w"))
    return sites, models


def ups_card():
    """One-line UPS summary from ups/ups_collect.py's latest.json, if UPS monitoring is set up."""
    try:
        latest = json.load(open(os.path.join(STATE, "ups", "latest.json")))
    except (OSError, ValueError):
        return None
    if not latest:
        return None
    live = [s for s in latest.values() if s]
    on_batt = [s for s in live if not s.get("on_mains")]
    missing = len(latest) - len(live)
    if on_batt:
        return {"label": "Battery backups", "value": f"{len(on_batt)} ON BATTERY", "state": "bad"}
    text = f"{len(live)} of {len(latest)} on mains"
    if live:
        text += f"\nLowest charge {min(s.get('charge') or 0 for s in live)}%"
    return {"label": "Battery backups", "value": text, "state": "warn" if missing else "ok"}


def read_state(name, default):
    try:
        return open(os.path.join(STATE, name), encoding="utf-8").read().strip() or default
    except OSError:
        return default


def write_screen(name, data):
    tmp = os.path.join(WWW, f".{name}.json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, os.path.join(WWW, f"{name}.json"))  # atomic: the TV never reads a half-written file


def live_buttons(buttons):
    """Buttons can show a state: {"id": "vm-mode", "label": "VM mode", "state_file": "/var/lib/x/mode",
    "labels": {"vm": "VM mode: ON", "ai": "VM mode: OFF"}, "colors": {"vm": "ok", "ai": "bad"}}
    -> the label and text color for the file's first line. Any button may also have a fixed "color"."""
    out = []
    for b in buttons:
        b = dict(b)
        if b.get("state_file"):
            try:
                value = open(b["state_file"], encoding="utf-8").readline().strip()
            except OSError:
                value = ""
            b["label"] = b.get("labels", {}).get(value, b["label"])
            b["color"] = b.get("colors", {}).get(value, b.get("color", ""))
            if os.path.exists(os.path.join(STATE, "busy-" + b["id"])):
                b["label"] = b.get("busy_label", b["label"] + " (switching...)")
                b["color"] = "warn"
        btn = {"id": b["id"], "label": b["label"]}
        if b.get("color"):
            btn["color"] = b["color"]   # ok / warn / bad = green / yellow / red text on the TV
        out.append(btn)
    return out


def default_help_menu():
    """The Help page (button id menu:help) unless config.json defines its own: everything about managing the hub
    in one place, with buttons that open the management pages right on the TV, in the web browser."""
    hub = CFG.get("hub_url", "").rstrip("/")
    buttons = [{"id": "screen:help", "label": "Using the remote"}]
    if hub:
        buttons += [{"id": f"browser:{hub}/setup/", "label": "Setup page"},
                    {"id": f"browser:{hub}/api/tvlog/view", "label": "TV debug log"}]
    if os.path.exists(os.path.join(WWW, "ups.json")):
        buttons.append({"id": "screen:ups", "label": "Battery backups"})
    return {"title": "Help", "buttons": buttons,
            "message": "Everything is set up on the hub's setup page: open it here, or on a phone or computer at "
                       + (f"{hub}/setup/" if hub else "http://HUB:8090/setup/") + ". Changes reach the TV within a minute."}


def help_page(now):
    """The "Help" detail page (button id screen:help): how to use the TV app with the remote."""
    hub = CFG.get("hub_url", "http://HUB:8090")
    return {
        "version": 1, "title": "Help", "updated": now.strftime("%Y-%m-%d %H:%M:%S"),
        "subtitle": "How to use the Roku AI Hub app with your remote",
        "columns": [
            {"heading": "Everywhere", "state": "ok", "lines": [
                "Up / Down: pick a button",
                "OK: press the button",
                "Back: go back a page",
                "Back on the home screen: close the app",
                "* (star) on the home screen: the app's menu",
                "   (reload the screens, change the hub address)",
                "",
                "Green, yellow and red bars on the cards",
                "mean OK, needs a look, and problem.",
            ]},
            {"heading": "In the web browser", "state": "ok", "lines": [
                "Arrows: move the pointer (hold to go faster)",
                "Push past the top or bottom edge: scroll",
                "OK: click where the pointer is",
                "<<  >>: scroll up / down",
                "Instant Replay: back a page",
                "* (star): menu with bookmarks, typing,",
                "   a web address, reload, leave",
                "Back: leave the browser",
                "",
                "Typing is easier from your phone:",
                "the setup page has a TV browser remote.",
            ]},
            {"heading": "Changing things", "state": "ok", "lines": [
                "Everything is set on the hub's setup page.",
                "Open it on a phone or computer:",
                f"   {hub}/setup/",
                "",
                "There you change the buttons, menu pages,",
                "bookmarks, weather, TVs and debug logging.",
                "Changes reach the TV within a minute.",
                "",
                "The setup page is also a bookmark in the",
                "web browser (if it's in your bookmarks).",
            ]},
        ],
        "footer": "Roku AI Hub  ·  github.com/SoylentAquamarine/roku-ai-lab",
    }


def main():
    os.makedirs(WWW, exist_ok=True)
    os.makedirs(STATE, exist_ok=True)
    now = datetime.now()
    sites, models = checks()
    down = [h for h, ok in sites.items() if not ok]
    mem = mem_free_gb()
    status = []
    if sites:
        status.append({"label": "Websites", "value": f"{len(sites) - len(down)} of {len(sites)} up"
                       + (f"\nDown: {', '.join(down)}" if down else ""), "state": "bad" if down else "ok"})
    status.append({"label": "Home server", "value": f"{CFG.get('server_name', 'Hub')}\n{uptime_text()}"
                   + (f", {mem:.1f} GB free RAM" if mem is not None else ""), "state": "ok"})
    if models is not None or CFG.get("show_ollama"):
        status.append({"label": "Local AI (Ollama)", "value": f"{models} models ready" if models else "Offline",
                       "state": "ok" if models else "warn"})
    ups = ups_card()
    if ups:
        status.append(ups)
    # Optional cards that just show a file's first line, e.g. {"label": "VM mode", "file": "/var/lib/x/mode"}
    for card in CFG.get("file_cards", []):
        try:
            value = open(card["file"], encoding="utf-8").readline().strip() or "?"
        except OSError:
            value = "unknown"
        status.append({"label": card.get("label", "Status"), "value": card.get("names", {}).get(value, value),
                       "state": "ok"})
    disk = disk_free_gb()
    status.append({"label": "Disk free", "value": f"{disk:.0f} GB", "state": "ok" if disk > 5 else "warn"})

    base = {
        "version": 2,
        "updated": now.strftime("%Y-%m-%d %H:%M:%S"),
        "refresh_seconds": CFG.get("refresh_seconds", 30),
        "theme": read_state("mode", "day"),
        "weather": weather(),
        "message": read_state("message", ""),
        "last_action": read_state("last_action", ""),
        "bookmarks": CFG.get("bookmarks", []),
        "debug": bool(CFG.get("debug", False)),   # TVs send a log line per step to /api/tvlog
    }
    home_cards = [c for c in status if c["state"] != "ok"][:2] or status[:2]
    for screen, room in CFG.get("screens", {"default": "Home"}).items():
        write_screen(screen, dict(base, screen=screen, room=room, title=CFG.get("title", "Home"),
                                  cards=home_cards, buttons=live_buttons(CFG.get("buttons", []))))
    write_screen("help", help_page(now))
    menus = dict(CFG.get("menus", {}))
    menus.setdefault("help", default_help_menu())
    if models is not None or CFG.get("ai_machines"):   # Local AI page (menu:ai, screen:ai) when Ollama is around
        import ollama
        menus.setdefault("ai", ollama.menu(CFG))
        write_screen("ai", ollama.page(now.strftime("%Y-%m-%d %H:%M:%S"), CFG))
    for name, menu in menus.items():
        write_screen(f"menu-{name}", dict(base, screen=f"menu-{name}", room="", title=menu.get("title", name),
                                          cards=status[:6], buttons=live_buttons(menu.get("buttons", [])),
                                          message=menu.get("message", "")))


if __name__ == "__main__":
    main()
