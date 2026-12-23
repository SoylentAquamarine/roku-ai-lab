#!/usr/bin/env python3
"""roku-ai-hub web server (home network only, port 8090). Feeds the Roku display app and runs its buttons.

GET  /roku/<screen>.json       screen data for the TV app (static files in www/roku/)
GET  /setup/                   setup page in a browser: bookmarks, browser home page, type into the TV browser
GET  /api/health               {"ok": true}
GET  /roku/lib.json, lib.zip   the TV screens as a component library (built by build_lib.py), loaded by the TV app
GET  /api/info                 hub address, screens version, list of actions (for the setup page)
GET  /api/config               bookmarks and browser home page
POST /api/config               save them: {"bookmarks": [{"name", "url"}], "browser": {"home"}}
GET  /api/config/full          the whole config.json;  POST saves a whole config.json (setup page)
GET  /api/tvlog?m=<text>       a TV app logging a step (debug logging: config "debug": true) -> state/tvlog.log
GET  /api/tvlog/view           the last 300 lines of the TV log, as text
POST /api/tvs/restart          restart the app on every Roku in config "rokus" (loads new screens)
POST /api/action/<name>        runs actions/<name> (or actions/<name>.py), then rebuilds the screens
POST /api/preview/<site>       screenshots a configured site for the TV (preview.py)
POST /api/ups/<name>           another machine's UPS readings (ups/ups_push.py)
POST /api/ai-services/<name>   an AI service's plan / usage, merged into ai-services/<name>.json (usage/claude_usage.py)
GET  /api/lights/login         is the hub signed in to Roku for the lights?   POST /api/lights/forget  sign out
POST /api/doom/start           Doom for one TV (game_doom.py): {"player", "look"} -> {"playing"}; {"player", "episode", "skill"} -> {"port"}
POST /api/games/<game>/<cmd>   games that run on the hub, shared by every TV and phone (game_hub.py)
GET  /play/                    the same games on a phone
*    /api/browser/*, /browser/frame.jpg   passed through to the browser service (browser/browser_service.py)

Env: HUB_BASE (default /srv/roku-ai-hub), HUB_PORT (8090), BROWSER_PORT (8091).
No login: run it only on a trusted home network, never expose it to the internet.
"""
import json, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

BASE = os.environ.get("HUB_BASE", "/srv/roku-ai-hub")
ACTIONS = os.path.join(BASE, "actions")
BIN = os.path.join(BASE, "bin")
PORT = int(os.environ.get("HUB_PORT", "8090"))
BROWSER = f"http://127.0.0.1:{os.environ.get('BROWSER_PORT', '8091')}"
NAME_OK = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")


def cfg():
    return json.load(open(os.path.join(BASE, "config.json"), encoding="utf-8"))


def save_cfg(c):
    p = os.path.join(BASE, "config.json")
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(c, f, indent=2, ensure_ascii=False)
    os.replace(p + ".tmp", p)


def rebuild_screens():
    subprocess.run([sys.executable, os.path.join(BIN, "update_status.py")], timeout=60,
                   env=dict(os.environ, HUB_QUICK="1"))


def touch(site):
    path = os.path.join(BASE, "state", f"preview-viewed-{site}")
    with open(path, "a"):
        os.utime(path, None)


TVLOG = os.path.join(BASE, "state", "tvlog.log")


def log_tv(ip, note):
    """Append one line from a TV to state/tvlog.log (kept under ~1 MB)."""
    try:
        if os.path.getsize(TVLOG) > 1_000_000:
            os.replace(TVLOG, TVLOG + ".1")
    except OSError:
        pass
    with open(TVLOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {ip}  {note}\n")


def check_full_config(c):
    """Light checks on a whole config.json sent by the setup page. Returns an error text or ''."""
    if not isinstance(c, dict):
        return "the settings must be a JSON object"
    for key, kind in (("buttons", list), ("menus", dict), ("screens", dict), ("rokus", dict),
                      ("bookmarks", list), ("sites", list)):
        if key in c and not isinstance(c[key], kind):
            return f'"{key}" has the wrong shape'
    lists = [c.get("buttons", [])] + [m.get("buttons", []) for m in c.get("menus", {}).values() if isinstance(m, dict)]
    for buttons in lists:
        for b in buttons:
            if not (isinstance(b, dict) and str(b.get("id", "")).strip() and str(b.get("label", "")).strip()):
                return "every button needs a label and a type"
    if not c.get("screens"):
        return "add at least one TV screen"
    return ""


def restart_tvs(hub_url):
    """Restart the app on every Roku in config "rokus", so they load the newest screens."""
    out = {}
    c = cfg()
    for room, ip in c.get("rokus", {}).items():
        if not ip:
            continue
        ecp = f"http://{ip}:8060"
        try:
            urllib.request.urlopen(urllib.request.Request(ecp + "/keypress/Home", data=b"", method="POST"), timeout=5)
            time.sleep(2)
            q = urllib.parse.urlencode({"server": c.get("hub_url") or hub_url, "screen": room})
            urllib.request.urlopen(urllib.request.Request(f"{ecp}/launch/dev?{q}", data=b"", method="POST"), timeout=8)
            out[room] = "restarted"
        except Exception as e:
            out[room] = f"didn't answer ({e})"
    return out


def clean_bookmarks(items):
    out = []
    for b in items if isinstance(items, list) else []:
        name, url = str(b.get("name", "")).strip()[:40], str(b.get("url", "")).strip()[:500]
        if name and re.match(r"^https?://\S+$", url):
            out.append({"name": name, "url": url})
    return out[:30]


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        # card and dungeon pictures never change: the TV may keep them for a day
        self.send_header("Cache-Control", "max-age=86400" if self.path.startswith(("/cards/", "/tiles/", "/sounds/")) else "no-store")
        super().end_headers()

    def send_json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def body_json(self, limit=65536):
        n = int(self.headers.get("Content-Length") or 0)
        if n > limit:
            raise ValueError("body too big")
        return json.loads(self.rfile.read(n)) if n else {}

    def send_diagram(self, name):
        """A Mermaid diagram from <HUB_BASE>/diagrams/<name>.mmd as a full-screen page. Open it on the TV with a
        button id browser:http://HUB:8090/diagrams/<name>.html (the hub's browser draws it)."""
        try:
            src = open(os.path.join(BASE, "diagrams", f"{name}.mmd"), encoding="utf-8").read()
        except OSError:
            return self.send_json(404, {"ok": False, "error": f"no diagram named {name}"})
        esc = src.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{name}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>html,body{{margin:0;background:#0e1621;color:#fff;font-family:system-ui,sans-serif}}
.mermaid{{text-align:center;padding:16px;margin:0}} .mermaid svg{{height:auto}}</style>
</head><body><pre class="mermaid">{esc}</pre>
<script type="module">
import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
// Big text for TVs: full size, not shrunk to fit; scroll around it with the remote (push the pointer past an edge).
mermaid.initialize({{ startOnLoad: true, theme: "dark", themeVariables: {{ fontSize: "20px" }},
                      flowchart: {{ useMaxWidth: false, padding: 4, nodeSpacing: 40, rankSpacing: 60 }} }});
</script></body></html>"""
        body = page.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def proxy_browser(self, method):
        """Pass a browser request to the browser service and copy its answer back."""
        data = self.rfile.read(int(self.headers.get("Content-Length") or 0)) if method == "POST" else None
        req = urllib.request.Request(BROWSER + self.path.split("?")[0], data=data, method=method,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                code, ctype, body = r.status, r.headers.get("Content-Type", "application/json"), r.read()
        except urllib.error.HTTPError as e:
            code, ctype, body = e.code, e.headers.get("Content-Type", "application/json"), e.read()
        except OSError as e:
            return self.send_json(503, {"ok": False, "error": f"browser service not running ({e})"})
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path.startswith("/api/browser/") or path == "/browser/frame.jpg":
            return self.proxy_browser("GET")
        if path == "/api/health":
            return self.send_json(200, {"ok": True})
        if path == "/api/config":
            c = cfg()
            return self.send_json(200, {"bookmarks": c.get("bookmarks", []), "browser": c.get("browser", {}),
                                        "screens": c.get("screens", {})})
        if path == "/api/config/full":
            return self.send_json(200, cfg())
        if path == "/api/lights/login":            # is there a Roku login? (never the login itself)
            import roku_lights as rl
            c = rl.cached()
            return self.send_json(200, {"signed_in": os.path.exists(rl.LOGIN) and c.get("error") != "login",
                                        "lights": sum(bool(d.get("light")) for d in c.get("devices", [])),
                                        "problem": c.get("problem", "")})
        if path == "/api/tvlog":
            # A TV app reporting a step (always for loading, and everything when config "debug" is on)
            q = urllib.parse.parse_qs(self.path.partition("?")[2])
            note = (q.get("m") or [""])[0][:500].replace("\n", " ")
            log_tv(self.client_address[0], note)
            return self.send_json(200, {"ok": True})
        if path == "/api/tvlog/view":
            try:
                lines = open(TVLOG, encoding="utf-8", errors="replace").read().splitlines()[-300:]
            except OSError:
                lines = ["(no TV log yet)"]
            body = ("\n".join(lines) + "\n").encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            return self.wfile.write(body)
        if path == "/api/info":
            try:
                lib = json.load(open(os.path.join(BASE, "www", "roku", "lib.json")))
            except (OSError, ValueError):
                lib = {}
            acts = sorted({os.path.splitext(n)[0] for n in os.listdir(ACTIONS) if not n.startswith(".")}) \
                if os.path.isdir(ACTIONS) else []
            return self.send_json(200, {"hub_url": f"http://{self.headers.get('Host', '')}", "lib": lib, "actions": acts})
        d = re.match(r"^/diagrams/([a-z0-9-]+)\.html$", path)
        if d:
            return self.send_diagram(d.group(1))
        if path in ("/setup", "/"):
            self.send_response(302)
            self.send_header("Location", "/setup/")
            return self.end_headers()
        v = re.match(r"^/preview/([a-z0-9.-]+)/index\.json$", path)
        if v and v.group(1) in cfg().get("sites", []):
            touch(v.group(1))  # someone is watching this site: keep re-capturing it every minute
        return super().do_GET()

    def log_request(self, code="-", size="-"):
        if not (self.path.startswith("/api/games/") and str(code) == "200"):   # TVs ask about once a second
            super().log_request(code, size)

    def do_POST(self):
        path = self.path.split("?")[0]
        g = re.match(r"^/api/games/([a-z0-9-]{1,40})/([a-z]{1,20})$", path)
        if g:
            import game_hub
            game_hub.refresh_screens = rebuild_screens
            try:
                return self.send_json(*game_hub.handle(g.group(1), g.group(2), self.body_json()))
            except (ValueError, AttributeError) as e:
                return self.send_json(400, {"ok": False, "error": str(e)})
        if path.startswith("/api/browser/"):
            return self.proxy_browser("POST")
        if path == "/api/doom/start":              # a Doom of your own; the TV gets its pictures from the port in the answer
            import game_doom
            try:
                return self.send_json(200, game_doom.start(self.body_json()))
            except (ValueError, OSError) as e:
                return self.send_json(500, {"ok": False, "error": str(e)})
        if path == "/api/config/full":
            try:
                new = self.body_json(limit=1_000_000)
            except ValueError as e:
                return self.send_json(400, {"ok": False, "error": f"not valid JSON ({e})"})
            err = check_full_config(new)
            if err:
                return self.send_json(400, {"ok": False, "error": err})
            new["bookmarks"] = clean_bookmarks(new.get("bookmarks", []))
            save_cfg(new)
            rebuild_screens()
            return self.send_json(200, {"ok": True})
        if path == "/api/lights/forget":           # delete the saved Roku login
            import roku_lights as rl
            for p in (rl.LOGIN, rl.CACHE):
                try:
                    os.remove(p)
                except FileNotFoundError:
                    pass
            rebuild_screens()
            return self.send_json(200, {"ok": True})
        if path == "/api/tvs/restart":
            return self.send_json(200, {"ok": True, "tvs": restart_tvs(f"http://{self.headers.get('Host', '')}")})
        if path == "/api/config":
            try:
                new = self.body_json()
            except ValueError as e:
                return self.send_json(400, {"ok": False, "error": str(e)})
            c = cfg()
            if "bookmarks" in new:
                c["bookmarks"] = clean_bookmarks(new["bookmarks"])
            if isinstance(new.get("browser"), dict):
                home = str(new["browser"].get("home", "")).strip()[:500]
                c.setdefault("browser", {})["home"] = home if re.match(r"^https?://\S+$", home) else ""
            save_cfg(c)
            rebuild_screens()
            return self.send_json(200, {"ok": True, "bookmarks": c.get("bookmarks", []), "browser": c.get("browser", {})})
        a = re.match(r"^/api/ai-services/([a-z0-9][a-z0-9-]{0,40})$", path)
        if a:  # an AI service's status (e.g. usage/claude_usage.py): merged into ai-services/<name>.json
            try:
                data = self.body_json()
            except ValueError as e:
                return self.send_json(400, {"ok": False, "error": str(e)})
            d = os.path.join(BASE, "ai-services")
            os.makedirs(d, exist_ok=True)
            p = os.path.join(d, f"{a.group(1)}.json")
            try:
                cur = json.load(open(p, encoding="utf-8"))
            except (OSError, ValueError):
                cur = {}
            cur.update(data)   # keys the sender leaves out (price, renewal date...) stay as they were
            with open(p + ".tmp", "w", encoding="utf-8") as f:
                json.dump(cur, f, indent=2, ensure_ascii=False)
            os.replace(p + ".tmp", p)
            rebuild_screens()
            return self.send_json(200, {"ok": True})
        u = re.match(r"^/api/ups/([a-z0-9][a-z0-9-]{0,40})$", path)
        if u:  # another machine reporting its UPS (ups_push.py); ups_collect.py picks it up
            try:
                data = self.body_json()
            except ValueError as e:
                return self.send_json(400, {"ok": False, "error": str(e)})
            data["received"] = int(time.time())
            d = os.path.join(BASE, "state", "ups")
            os.makedirs(d, exist_ok=True)
            tmp = os.path.join(d, f".remote-{u.group(1)}.tmp")
            with open(tmp, "w") as f:
                json.dump(data, f)
            os.replace(tmp, os.path.join(d, f"remote-{u.group(1)}.json"))
            return self.send_json(200, {"ok": True})
        p = re.match(r"^/api/preview/([a-z0-9.-]+)$", path)
        if p:
            site = p.group(1)
            if site not in cfg().get("sites", []):
                return self.send_json(404, {"ok": False, "error": f"not a configured site: {site}"})
            touch(site)
            try:
                r = subprocess.run([sys.executable, os.path.join(BIN, "preview.py"), site],
                                   capture_output=True, text=True, timeout=90)
            except subprocess.TimeoutExpired:
                return self.send_json(500, {"ok": False, "error": "screenshot timed out"})
            if r.returncode != 0:
                return self.send_json(500, {"ok": False, "error": (r.stderr or r.stdout).strip()[-200:]})
            return self.send_json(200, dict(json.loads(r.stdout.strip().splitlines()[-1]), ok=True))
        m = re.match(r"^/api/action/([^/?]+)$", path)
        if not m or not NAME_OK.match(m.group(1)):
            return self.send_json(404, {"ok": False, "error": "unknown action"})
        script = os.path.join(ACTIONS, m.group(1))
        if m.group(1).startswith("light-"):      # one light's buttons share a script: light-<key>-<what>
            cmd = [sys.executable, os.path.join(ACTIONS, "light.py"), m.group(1)]
        elif os.path.isfile(script + ".py"):
            cmd = [sys.executable, script + ".py"]
        elif os.path.isfile(script) and os.access(script, os.X_OK):
            cmd = [script]
        else:
            return self.send_json(404, {"ok": False, "error": f"no action named {m.group(1)}"})
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            ok, out = r.returncode == 0, (r.stdout + r.stderr).strip()[-300:]
        except subprocess.TimeoutExpired:
            ok, out = False, "timed out"
        rebuild_screens()
        self.log_message("action %s -> %s %s", m.group(1), "ok" if ok else "FAILED", out.replace("\n", " | "))
        return self.send_json(200 if ok else 500, {"ok": ok, "action": m.group(1), "output": out})


if __name__ == "__main__":
    handler = partial(Handler, directory=os.path.join(BASE, "www"))
    ThreadingHTTPServer(("0.0.0.0", PORT), handler).serve_forever()
