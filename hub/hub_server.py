#!/usr/bin/env python3
"""roku-ai-hub web server (home network only, port 8090). Feeds the Roku display app and runs its buttons.

GET  /roku/<screen>.json       screen data for the TV app (static files in www/roku/)
GET  /setup/                   setup page in a browser: bookmarks, browser home page, type into the TV browser
GET  /api/health               {"ok": true}
GET  /api/config               the settings the setup page can change
POST /api/config               save them: {"bookmarks": [{"name", "url"}], "browser": {"home"}}
POST /api/action/<name>        runs actions/<name> (or actions/<name>.py), then rebuilds the screens
POST /api/preview/<site>       screenshots a configured site for the TV (preview.py)
POST /api/ups/<name>           another machine's UPS readings (ups/ups_push.py)
*    /api/browser/*, /browser/frame.jpg   passed through to the browser service (browser/browser_service.py)

Env: HUB_BASE (default /srv/roku-ai-hub), HUB_PORT (8090), BROWSER_PORT (8091).
No login: run it only on a trusted home network, never expose it to the internet.
"""
import json, os, re, subprocess, sys, time, urllib.error, urllib.request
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


def clean_bookmarks(items):
    out = []
    for b in items if isinstance(items, list) else []:
        name, url = str(b.get("name", "")).strip()[:40], str(b.get("url", "")).strip()[:500]
        if name and re.match(r"^https?://\S+$", url):
            out.append({"name": name, "url": url})
    return out[:30]


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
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
        if path in ("/setup", "/"):
            self.send_response(302)
            self.send_header("Location", "/setup/")
            return self.end_headers()
        v = re.match(r"^/preview/([a-z0-9.-]+)/index\.json$", path)
        if v and v.group(1) in cfg().get("sites", []):
            touch(v.group(1))  # someone is watching this site: keep re-capturing it every minute
        return super().do_GET()

    def do_POST(self):
        path = self.path.split("?")[0]
        if path.startswith("/api/browser/"):
            return self.proxy_browser("POST")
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
        if os.path.isfile(script + ".py"):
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
