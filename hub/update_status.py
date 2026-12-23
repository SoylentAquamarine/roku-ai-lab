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
  game:<name>          a game (channels/roku-ai-ui/components/games); menu:games lists them all
  doom:                Doom, running on the hub (doom/, game_doom.py); on the Games page once it's built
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


def port_open(port, host="127.0.0.1"):
    import socket
    try:
        with socket.create_connection((host, port), timeout=1):
            return True
    except OSError:
        return False


def websites_menu(sites):
    """The Websites page (button id menu:websites): one tile per site in config "sites", green when it answers,
    red when it doesn't. OK opens the site in the TV's web browser."""
    buttons = []
    for host, ok in sites.items():
        buttons.append({"id": f"browser:https://{host}/", "label": host,
                        "detail": "Online  ·  open it" if ok else "NOT ANSWERING", "color": "ok" if ok else "bad"})
    buttons.append({"id": "refresh", "label": "Check again", "detail": "Test every site right now"})
    return {"title": "Websites", "buttons": buttons}


def run(cmd, timeout=8):
    import subprocess
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def os_name():
    try:
        for line in open("/etc/os-release"):
            if line.startswith("PRETTY_NAME="):
                return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    import platform
    return f"{platform.system()} {platform.release()}"


def cpu_name():
    try:
        for line in open("/proc/cpuinfo"):
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    import platform
    return platform.processor() or "unknown"


def vbox_status():
    """None when VirtualBox isn't installed, else {"version", "driver_ok", "vms": [{name, state, memory, cpus, os}]}."""
    if not shutil.which("VBoxManage"):
        return None
    vms = []
    for line in run(["VBoxManage", "list", "vms"]).splitlines():
        if not line.startswith('"'):
            continue
        name, uuid = line[1:].split('" ', 1)
        info = {}
        for kv in run(["VBoxManage", "showvminfo", uuid.strip("{} "), "--machinereadable"]).splitlines():
            if "=" in kv:
                k, v = kv.split("=", 1)
                info[k.strip('"')] = v.strip('"')
        vms.append({"name": name, "state": info.get("VMState", "unknown"), "memory": info.get("memory", "?"),
                    "cpus": info.get("cpus", "?"), "os": info.get("ostype", "?")})
    return {"version": run(["VBoxManage", "--version"]).strip(), "driver_ok": os.path.exists("/dev/vboxdrv"),
            "vms": vms}


VM_STATES = {"running": "Running", "saved": "Saved (asleep)", "poweroff": "Off", "paused": "Paused",
             "aborted": "Stopped unexpectedly",
             "aborted-saved": "Stopped, saved state kept"}


def device_pages(now):
    """The hub computer as a device: menu-server (button id menu:server) with tiles in this fixed order:
    System, Services, Network, then one tile per app installed on it (VirtualBox when it's there).
    Every managed device should follow the same order. Returns ({menu name: menu}, {screen name: page})."""
    import platform, socket
    stamp = now.strftime("%Y-%m-%d %H:%M:%S")
    name = CFG.get("server_name", platform.node())
    mem = mem_free_gb()
    total = None
    try:
        for line in open("/proc/meminfo"):
            if line.startswith("MemTotal:"):
                total = int(line.split()[1]) / 1048576
    except OSError:
        pass
    du = shutil.disk_usage(BASE)
    health = [f"Uptime: {uptime_text()[3:]}",
              f"Memory free: {mem:.1f} of {total:.1f} GB" if mem is not None and total else "Memory: unknown",
              f"Disk free: {du.free / 1e9:.0f} of {du.total / 1e9:.0f} GB"]
    try:
        load = os.getloadavg()
        health.append(f"Load: {load[0]:.2f}  {load[1]:.2f}  {load[2]:.2f}")
    except OSError:
        pass
    try:
        health.append(f"CPU temperature: {int(open('/sys/class/thermal/thermal_zone0/temp').read()) / 1000:.0f} °C")
    except (OSError, ValueError):
        pass
    hardware = [f"Computer: {name}", f"Host name: {platform.node()}", f"System: {os_name()}",
                f"Kernel: {platform.release()}", f"CPU: {cpu_name()}", f"Cores: {os.cpu_count()}"]
    services = CFG.get("services", [{"name": "Roku AI hub", "port": 8090}, {"name": "TV web browser", "port": 8091},
                                     {"name": "Home Assistant", "port": 8123}, {"name": "Ollama (local AI)", "port": 11434}])
    up = {sv["name"]: port_open(sv["port"]) for sv in services}
    n_up = sum(up.values())
    svc_lines = [f"{n}: {'running' if ok else 'NOT RUNNING'}  (port {sv['port']})"
                 for (n, ok), sv in zip(up.items(), services)]
    ip = ""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
    except OSError:
        pass
    gw = ""
    for line in run(["ip", "route"]).splitlines():
        if line.startswith("default via"):
            gw = line.split()[2]
            break
    ifaces = [" ".join(l.split()[:3]) for l in run(["ip", "-br", "addr"]).splitlines() if not l.startswith("lo")]
    net = [f"Address: {ip or 'unknown'}", f"Gateway: {gw or 'unknown'}", f"Host name: {platform.node()}",
           f"Hub: http://{ip}:8090/setup/", "", "Interfaces:"] + [f"   {i}" for i in ifaces[:8]]
    low_disk = du.free / 1e9 < 5
    pages = {
        "server-system": {"title": f"{name}  ·  System", "subtitle": "Health and hardware", "updated": stamp,
                          "columns": [{"heading": "Health", "state": "warn" if low_disk else "ok", "lines": health},
                                      {"heading": "Hardware", "state": "ok", "lines": hardware}]},
        "server-services": {"title": f"{name}  ·  Services", "updated": stamp,
                            "subtitle": "Each service is checked by trying its port on this computer",
                            "columns": [{"heading": f"{n_up} of {len(up)} running",
                                         "state": "ok" if n_up == len(up) else "warn", "lines": svc_lines}]},
        "server-network": {"title": f"{name}  ·  Network", "subtitle": "How this computer is connected",
                           "updated": stamp, "columns": [{"heading": "Network", "state": "ok", "lines": net}]},
    }
    buttons = [
        {"id": "screen:server-system", "label": "System",
         "detail": f"{uptime_text().capitalize()}, {mem:.1f} GB RAM free" if mem is not None else uptime_text(),
         "color": "warn" if low_disk else "ok"},
        {"id": "screen:server-services", "label": "Services", "detail": f"{n_up} of {len(up)} running",
         "color": "ok" if n_up == len(up) else "warn"},
        {"id": "screen:server-network", "label": "Network", "detail": ip or "unknown", "color": "ok"},
    ]
    menus = {}
    vb = vbox_status()
    if vb is not None:
        vm_lines, vm_tiles = [], []
        for v in vb["vms"]:
            st = VM_STATES.get(v["state"], v["state"])
            vm_tiles.append(f"{v['name']}: {st}")
            vm_lines += [v["name"], f"   State: {st}", f"   Memory: {v['memory']} MB  ·  CPUs: {v['cpus']}",
                         f"   Guest OS: {v['os']}", ""]
        drv = ["Kernel driver: loaded" if vb["driver_ok"] else "Kernel driver: NOT LOADED",
               "" if vb["driver_ok"] else "VMs can't start until it's rebuilt:",
               "" if vb["driver_ok"] else "   sudo /sbin/vboxconfig"]
        pages["virtualbox"] = {"title": f"{name}  ·  VirtualBox", "subtitle": f"VirtualBox {vb['version']}",
                               "updated": stamp,
                               "columns": [{"heading": "Virtual machines", "state": "ok" if vb["vms"] else "warn",
                                            "lines": vm_lines or ["No VMs set up yet."]},
                                           {"heading": "VirtualBox", "state": "ok" if vb["driver_ok"] else "bad",
                                            "lines": [f"Version: {vb['version']}"] + [d for d in drv if d]}]}
        vb_buttons = [{"id": "screen:virtualbox", "label": "Virtual machines",
                       "detail": "  ·  ".join(vm_tiles) or "None set up",
                       "color": "ok" if vb["driver_ok"] else "bad"}]
        for b in CFG.get("controls", []):
            if b.get("id") == "vm-mode":
                vb_buttons.append(b)
        buttons.append({"id": "menu:virtualbox", "label": "VirtualBox",
                        "detail": ("  ·  ".join(vm_tiles) or "No VMs") if vb["driver_ok"] else "Driver not loaded",
                        "color": "ok" if vb["driver_ok"] else "bad"})
        menus["virtualbox"] = {"title": "VirtualBox", "buttons": vb_buttons}
    menus["server"] = {"title": name, "buttons": buttons}
    return menus, pages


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
        return {"label": "Battery backups", "value": f"{len(on_batt)} ON BATTERY", "state": "bad", "id": "screen:ups"}
    text = f"{len(live)} of {len(latest)} on mains"
    if live:
        text += f"\nLowest charge {min(s.get('charge') or 0 for s in live)}%"
    return {"label": "Battery backups", "value": text, "state": "warn" if missing else "ok", "id": "screen:ups"}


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


def menu_cards(menu, status):
    """Status cards for a menu page: none unless the menu asks. "cards": "all" shows every card (up to six);
    a list of labels or ids shows just those, e.g. "cards": ["Local AI (Ollama)"]."""
    want = menu.get("cards") or []
    if want == "all":
        return status[:6]
    return [c for c in status if c["label"] in want or c.get("id") in want][:6]


def controls(theme):
    """The controls bar on the right of every TV screen: commands rather than places to go.
    Config "controls" lists them like buttons; by default one Day / Night toggle (actions/theme-toggle.py)
    that shows which mode is on. Separate day-mode / night-mode controls still work: the current one is "active"."""
    items = CFG.get("controls") or [{"id": "theme-toggle", "label": "Day / Night"}]
    out = live_buttons(items)
    for o in out:
        if o["id"] == "theme-toggle":
            o["label"] = "DAY  /  night" if theme == "day" else "day  /  NIGHT"
            o["detail"] = "Day mode on" if theme == "day" else "Night mode on"
            o["color"] = "0xF2C94CFF" if theme == "day" else "0x8C9EFFFF"   # sun yellow / moon blue
            o["active"] = True
        elif o["id"] == f"{theme}-mode":
            o["active"] = True
    return out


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
        if b.get("detail"):
            btn["detail"] = b["detail"]   # a short line under the tile's name on the TV
        if b["id"] == "menu:games" and not b.get("pics"):
            b.update(pics=["farm-5", "farm-0"], tint="0x8A2F28FF")
        for k in ("pics", "tint"):          # pictures and a colour for the tile
            if b.get(k):
                btn[k] = b[k]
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


# Every game: id, name, familiar name, tile colour, pictures (from channels/roku-ai-ui/images)
G = {g[0]: g for g in [
    ("invaders", "Coop Invaders", "Space Shooter", "0x3B3F7AFF", ["hen-2", "egg"]),
    ("snake", "Duck Parade", "Snake", "0x2F6B3CFF", ["farm-10", "chick"]),
    ("blocks", "Egg Crate", "Falling Blocks", "0x8A6238FF", ["egg", "chick"]),
    ("bricks", "Barn Buster", "Brick Breaker", "0x8A2F28FF", ["farm-5", "farm-9"]),
    ("fly", "When Pigs Fly", "Flappy Flyer", "0x2C6CA0FF", ["fly-up"]),
    ("maze", "Corn Maze", "3D Maze", "0x5F7A2AFF", ["farm-4", "farm-11"]),
    ("chess", "Barnyard Chess", "Chess", "0x6B4A2FFF", ["chess-n", "chess-q"]),
    ("four", "Cows and Pigs", "Four in a Row", "0xA83A30FF", ["farm-11", "farm-8"]),
    ("reversi", "Black Sheep", "Reversi", "0x4C7A3AFF", ["farm-6"]),
    ("goats", "Crazy Goats", "Crazy Eights", "0x2F6B4AFF", ["farm-9"]),
    ("solitaire", "Haystack Solitaire", "Klondike", "0x8A5A1EFF", ["hay", "farm-2"]),
    ("poker", "Barn Poker", "Video Poker", "0x7A2F3AFF", ["farm-1", "suit-1"]),
    ("blackjack", "Foxy 21", "Blackjack", "0x2F5A6BFF", ["farm-3"]),
    ("highlow", "High Hen, Low Hen", "Higher or Lower", "0x6B3F7AFF", ["farm-0", "egg"]),
    ("2048", "2048 Eggs", "Number Merge", "0x9A6A1EFF", ["egg", "farm-0"]),
    ("mines", "Skunk Patrol", "Minesweeper", "0x4C8A3FFF", ["skunk", "flag"]),
    ("boxes", "Horse Power", "Sokoban", "0x5A6B2AFF", ["farm-1", "hay"]),
    ("lights", "Bedtime in the Barn", "Light Switches", "0x33285AFF", ["farm-11"]),
    ("pairs", "Barn Pairs", "Memory Match", "0x8A3A4AFF", ["farm-8", "farm-2"]),
    ("echo", "Farmer Says", "Memory Lights", "0x2C6B73FF", ["farm-6", "farm-10"]),
    ("word", "Wise Owl Words", "Word Guess", "0x4A3A6BFF", ["owl"]),
    ("rpg", "Cluck and Dagger", "Turn-Based RPG", "0x5A2A3AFF", ["farm-3", "farm-10"]),
    ("trivia", "Pecking Order", "Trivia", "0x2F5C7AFF", ["farm-0", "owl"]),
]}
SECTIONS = [
    ("arcade", "Arcade Games", "0x3B3F7AFF", ["hen-2", "tractor"], ["invaders", "snake", "blocks", "bricks", "fly", "maze"]),
    ("board", "Board Games", "0xA83A30FF", ["farm-11", "farm-8"], ["four", "reversi"]),
    ("cards", "Card Games", "0x2F6B4AFF", ["farm-3", "suit-1"], ["goats", "solitaire", "poker", "blackjack", "highlow"]),
    ("puzzles", "Puzzle Games", "0x5A6B2AFF", ["farm-1", "hay"], ["2048", "mines", "boxes", "lights", "pairs", "echo", "word"]),
    ("together", "Play Together", "0x5A2A3AFF", ["farm-9", "farm-10"], ["rpg", "trivia", "goats"]),
]


def lobby_tiles():
    """A "Join" tile for every open lobby (game_hub.py writes state/lobbies.json)."""
    try:
        d = json.load(open(os.path.join(STATE, "lobbies.json"), encoding="utf-8"))
        if time.time() - d["time"] > 1800:
            return []
        return [{"id": f"game:{x['game']}", "label": x["host"], "detail": f"Join {x['title']}", "tint": "0xC9861AFF", "pics": G[x["game"]][4]}
                for x in d["lobbies"]][:2]
    except (OSError, ValueError, KeyError):
        return []


def doom_tile():
    """Barnyard Doom has its own tile on the Games page, once it's built on this hub (doom/build.sh)."""
    if not os.path.exists(os.path.join(BASE, "doom", "barn_doom")):
        return []
    return [{"id": "doom:", "label": "Doom", "detail": "Barnyard edition", "tint": "0x5A1410FF", "pics": ["doom-chicken"]}]


def games_menus():
    """The Games page (menu:games) with one tile per section, and a page per section."""
    import game_cards
    out = {"games": {"title": "Games", "buttons": [
        {"id": f"menu:{i}", "label": n, "detail": "On several TVs" if i == "together" else f"{len(g)} games", "tint": t, "pics": p}
        for i, n, t, p, g in SECTIONS] + doom_tile() + lobby_tiles()}}
    for i, n, _t, _p, games in SECTIONS:
        out[i] = {"title": n, "buttons": [{"id": f"game:{g}", "label": G[g][1], "detail": f"({G[g][2]})", "tint": G[g][3], "pics": G[g][4]}
                                          for g in games]}
    deck = {d[0]: d[1] for d in game_cards.DECKS}[game_cards.chosen_deck()]
    out["cards"]["buttons"].append({"id": "game:decks", "label": "Choose the deck", "detail": f"Now: {deck}", "tint": "0x35506BFF",
                                    "pics": ["suit-0", "suit-2"]})
    out["together"]["message"] = "Create a lobby, and other Rokus and phones can join before you start."
    return out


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
                "Arrows: tap to nudge the pointer, hold to go",
                "   faster; it snaps to links and buttons",
                "Push past the top or bottom edge: scroll",
                "OK: click where the pointer is",
                "<<  >>: scroll up / down",
                "Instant Replay: back a page",
                "* (star): menu with bookmarks, typing,",
                "   a web address, reload, leave",
                "Back: leave the browser",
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
                       + (f"\nDown: {', '.join(down)}" if down else ""), "state": "bad" if down else "ok",
                       "id": "menu:websites"})
    status.append({"label": "Home server", "value": f"{CFG.get('server_name', 'Hub')}\n{uptime_text()}"
                   + (f", {mem:.1f} GB free RAM" if mem is not None else ""), "state": "ok",
                   "id": "menu:server"})
    if models is not None or CFG.get("show_ollama"):
        status.append({"label": "Local AI (Ollama)", "value": f"{models} models ready" if models else "Offline",
                       "state": "ok" if models else "warn", "id": "menu:ai"})
    ups = ups_card()
    if ups:
        status.append(ups)
    # Optional cards that just show a file's first line, e.g. {"label": "VM mode", "file": "/var/lib/x/mode"}
    for card in CFG.get("file_cards", []):
        try:
            value = open(card["file"], encoding="utf-8").readline().strip() or "?"
        except OSError:
            value = "unknown"
        fc = {"label": card.get("label", "Status"), "value": card.get("names", {}).get(value, value), "state": "ok"}
        if card.get("id"):
            fc["id"] = card["id"]   # the tile for the button with this id shows this card
        status.append(fc)
    disk = disk_free_gb()
    status.append({"label": "Disk free", "value": f"{disk:.0f} GB", "state": "ok" if disk > 5 else "warn",
                   "id": "screen:server-system"})

    base = {
        "version": 2,
        "updated": now.strftime("%Y-%m-%d %H:%M:%S"),
        "refresh_seconds": CFG.get("refresh_seconds", 30),
        "theme": read_state("mode", "day"),
        "weather": weather(),
        "message": read_state("message", ""),
        "last_action": read_state("last_action", ""),
        "bookmarks": CFG.get("bookmarks", []),
        "deck": __import__("game_cards").chosen_deck(),
        "debug": bool(CFG.get("debug", False)),   # TVs send a log line per step to /api/tvlog
    }
    base["controls"] = controls(base["theme"])
    home_cards = [c for c in status if c["state"] != "ok"][:2] or status[:2]
    for screen, room in CFG.get("screens", {"default": "Home"}).items():
        write_screen(screen, dict(base, screen=screen, room=room, title=CFG.get("title", "Home"),
                                  cards=home_cards, buttons=live_buttons(CFG.get("buttons", [])) + lobby_tiles()))
    write_screen("help", help_page(now))
    dev_menus, dev_pages = device_pages(now)
    for name, page in dev_pages.items():
        write_screen(name, page)
    menus = dict(CFG.get("menus", {}))
    menus.setdefault("help", default_help_menu())
    for name, menu in games_menus().items():
        menus.setdefault(name, menu)
    for name, menu in dev_menus.items():
        menus.setdefault(name, menu)
    import ai_services   # paid AI subscriptions (menu:ai-services), one JSON file per service
    subs = ai_services.load(BASE)
    for sub in subs:
        write_screen(f"ai-sub-{sub['_slug']}", ai_services.page(sub, now.strftime("%Y-%m-%d %H:%M:%S")))
    menus.setdefault("ai-services", ai_services.menu(subs, f"{models} models ready" if models else "Ollama offline"))
    if sites:
        menus.setdefault("websites", websites_menu(sites))
    if models is not None or CFG.get("ai_machines"):   # Local AI page (menu:ai, screen:ai) when Ollama is around
        import ollama
        menus.setdefault("ai", ollama.menu(CFG))
        write_screen("ai", ollama.page(now.strftime("%Y-%m-%d %H:%M:%S"), CFG))
    if "lights" in menus:   # Roku bulbs: a tile per light, or the sign-in steps
        try:
            import roku_lights
            menus.update(roku_lights.menus(menus["lights"], quick=bool(os.environ.get("HUB_QUICK"))))
        except Exception as e:
            print(f"lights page: {e}")
    for name, menu in menus.items():
        write_screen(f"menu-{name}", dict(base, screen=f"menu-{name}", room="", title=menu.get("title", name),
                                          cards=menu_cards(menu, status), buttons=live_buttons(menu.get("buttons", [])),
                                          message=menu.get("message", "")))


if __name__ == "__main__":
    main()
