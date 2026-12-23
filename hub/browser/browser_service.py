#!/usr/bin/env python3
"""roku-ai-hub: remote web browser for a Roku TV.

A Roku can't render web pages, so the hub runs a headless Chromium and the TV shows screenshots of it.
The TV's remote moves a cursor; clicks, scrolling and typing are sent back here.

Runs as its own small service on 127.0.0.1:8091 (single-threaded, because Playwright's sync API isn't
thread-safe). The main hub server proxies /api/browser/* and /browser/frame.jpg to it.

GET  /api/browser/state        {open, url, title, version, width, height}
GET  /browser/frame.jpg        newest screenshot (JPEG)
POST /api/browser/aim          {x,y,reach} -> {aim: {x,y}}: middle of the nearest link or button, or {}
POST /api/browser/<cmd>        JSON body; cmd = start | open {url} | click {x,y} | scroll {dy} | type {text, enter}
                               | key {key} | back | forward | reload | close
Chromium closes itself after IDLE_MIN minutes with no requests, to give the memory back.

Needs: pip install playwright; playwright install chromium   (see hub/README.md)
Env:   HUB_BASE (default /srv/roku-ai-hub), BROWSER_PORT (8091), PLAYWRIGHT_BROWSERS_PATH
"""
import json, os, re, sys, threading, time
from http.server import BaseHTTPRequestHandler, HTTPServer

BASE = os.environ.get("HUB_BASE", "/srv/roku-ai-hub")
PORT = int(os.environ.get("BROWSER_PORT", "8091"))
W, H = 1280, 720
IDLE_MIN = 10
SETTLE_S = 0.8   # wait after an action so the page can react before the screenshot


# The clickable thing under a point, or the nearest one within "reach" pixels: its middle, for the TV's pointer to snap
# to. Big things (videos, text areas, whole cards) are left alone, and so are things covered by something else.
AIM_JS = """([x, y, reach]) => {
  const want = 'a[href],button,input,select,textarea,summary,label,[role=button],[role=link],[role=checkbox],[role=menuitem],[role=tab],[role=option],[role=switch],[onclick],[tabindex]:not([tabindex="-1"])';
  const all = [];
  const walk = (root) => { for (const e of root.querySelectorAll('*')) { if (e.matches(want)) all.push(e); if (e.shadowRoot) walk(e.shadowRoot); } };
  walk(document);
  let best = null;
  for (const e of all) {
    for (const r of e.getClientRects()) {
      if (r.width < 4 || r.height < 4 || r.width > 460 || r.height > 130) continue;
      const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
      if (cx < 0 || cy < 0 || cx >= innerWidth || cy >= innerHeight) continue;
      const dx = Math.max(r.left - x, 0, x - r.right), dy = Math.max(r.top - y, 0, y - r.bottom);
      const d = Math.hypot(dx, dy);
      if (d > reach) continue;
      const rank = d * 1000 + r.width * r.height / 1000;      // closest first, then the smallest
      if (best && rank >= best.rank) continue;
      let top = document.elementFromPoint(cx, cy);
      while (top && top.shadowRoot) { const t = top.shadowRoot.elementFromPoint(cx, cy); if (!t || t === top) break; top = t; }
      if (top && top !== e && !e.contains(top) && !top.contains(e)) continue;
      best = { x: cx, y: cy, rank };
    }
  }
  return best && { x: best.x, y: best.y };
}"""


class Browser:
    def __init__(self):
        self.pw = self.browser = self.page = None
        self.frame = b""
        self.version = 0
        self.shot_at = 0.0
        self.last_use = time.time()

    def ensure(self):
        if self.page and not self.page.is_closed():
            return
        from playwright.sync_api import sync_playwright
        if not self.pw:
            self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch(args=["--disable-gpu", "--no-sandbox"])
        ctx = self.browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=1,
                                       ignore_https_errors=True)
        self.page = ctx.new_page()
        home = config().get("browser", {}).get("home") or "about:blank"
        self.go(home)

    def go(self, url):
        if not re.match(r"^[a-z]+:", url):
            url = "http://" + url if "." in url and " " not in url else \
                  "https://duckduckgo.com/html/?q=" + url.replace(" ", "+")
        try:
            self.page.goto(url, wait_until="domcontentloaded", timeout=20000)
        except Exception as e:  # timeouts still leave a partly loaded page worth showing
            print(f"goto {url}: {e}", file=sys.stderr)

    def snap(self):
        try:
            self.frame = self.page.screenshot(type="jpeg", quality=70)
            self.version += 1
            self.shot_at = time.time()
        except Exception as e:
            print(f"screenshot: {e}", file=sys.stderr)

    def state(self):
        is_open = bool(self.page and not self.page.is_closed())
        if is_open and time.time() - self.shot_at > 2.5:   # keep live pages (clocks, videos) fresh
            self.snap()
        return {"open": is_open, "url": self.page.url if is_open else "",
                "title": (self.page.title() if is_open else ""), "version": self.version,
                "width": W, "height": H}

    def close(self):
        try:
            if self.browser:
                self.browser.close()
        except Exception:
            pass
        self.browser = self.page = None

    def aim(self, a):
        """{"x", "y"} of the middle of the link or button near a point, or {} (a quick question: no new screenshot)."""
        if not self.page or self.page.is_closed():
            return {}
        try:
            return self.page.evaluate(AIM_JS, [float(a["x"]), float(a["y"]), float(a.get("reach", 24))]) or {}
        except Exception as e:           # the page is busy changing: just don't snap
            print(f"aim: {e}", file=sys.stderr)
            return {}

    def lights_login(self):
        """After the owner signed in to my.roku.com in this browser: keep that login for the lights (roku_lights.py).
        It's checked with Roku first and saved in the owner's private file; it is never returned, logged or printed."""
        if not self.page or self.page.is_closed():
            return "Do step 1 first: sign in to Roku in the TV's browser"
        try:
            from roku_smarthome import RokuSmartHome
        except ImportError:
            return "The hub needs the roku-smarthome program (see docs/roku-smart-bulbs.md)"
        cookies = self.page.context.cookies(["https://my.roku.com/smarthome"])
        if not any(c["name"] == "ks.session" and c["value"] for c in cookies):
            return "Not signed in to Roku yet. Do step 1 first"
        rk = RokuSmartHome()
        try:
            rk.import_cookie_header("; ".join(f"{c['name']}={c['value']}" for c in cookies), verify=True)
            return "ok"
        except Exception as e:
            print(f"lights login: {type(e).__name__}", file=sys.stderr)
            return "Roku didn't accept the sign-in. Do step 1 again"
        finally:
            rk.close()

    def do(self, cmd, a):
        if cmd == "close":
            self.close()
            return
        self.ensure()
        p = self.page
        if cmd == "start":       # open the browser (home page) or keep the current page
            pass
        elif cmd == "open":
            self.go(str(a.get("url", "")).strip() or "about:blank")
        elif cmd == "click":
            p.mouse.click(float(a["x"]), float(a["y"]))
        elif cmd == "scroll":
            p.mouse.move(float(a.get("x", W / 2)), float(a.get("y", H / 2)))
            p.mouse.wheel(float(a.get("dx", 0)), float(a.get("dy", 0 if "dx" in a else 600)))
        elif cmd == "type":
            p.keyboard.type(str(a.get("text", "")), delay=10)
            if a.get("enter"):
                p.keyboard.press("Enter")
        elif cmd == "key":
            k = str(a.get("key", ""))
            if k not in ("Enter", "Backspace", "Tab", "Escape", "ArrowUp", "ArrowDown", "PageUp", "PageDown", "Home", "End"):
                raise ValueError(f"key not allowed: {k}")
            p.keyboard.press(k)
        elif cmd == "back":
            p.go_back(wait_until="domcontentloaded", timeout=15000)
        elif cmd == "forward":
            p.go_forward(wait_until="domcontentloaded", timeout=15000)
        elif cmd == "reload":
            p.reload(wait_until="domcontentloaded", timeout=20000)
        else:
            raise ValueError(f"unknown command: {cmd}")
        time.sleep(SETTLE_S)
        self.snap()


def config():
    try:
        return json.load(open(f"{BASE}/config.json"))
    except (OSError, ValueError):
        return {}


B = Browser()


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        B.last_use = time.time()
        path = self.path.split("?")[0]
        if path == "/api/browser/state":
            return self.reply(200, B.state())
        if path == "/browser/frame.jpg":
            if not B.frame:
                return self.reply(404, {"ok": False, "error": "no page open yet"})
            return self.reply(200, B.frame, "image/jpeg")
        self.reply(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        B.last_use = time.time()
        m = re.match(r"^/api/browser/([a-z]+)$", self.path.split("?")[0])
        if not m:
            return self.reply(404, {"ok": False, "error": "not found"})
        n = int(self.headers.get("Content-Length") or 0)
        try:
            a = json.loads(self.rfile.read(n) or b"{}") if n else {}
            if m.group(1) == "aim":
                return self.reply(200, {"ok": True, "aim": B.aim(a)})
            if m.group(1) == "lightslogin":
                return self.reply(200, {"text": B.lights_login()})
            B.do(m.group(1), a)
        except Exception as e:
            return self.reply(500, {"ok": False, "error": str(e)[:200]})
        self.reply(200, dict(B.state(), ok=True))

    def log_message(self, fmt, *args):
        pass


class Server(HTTPServer):
    def service_actions(self):
        # Runs on the server thread between requests: close an idle Chromium to free memory.
        if B.page and time.time() - B.last_use > IDLE_MIN * 60:
            B.close()


if __name__ == "__main__":
    srv = Server(("127.0.0.1", PORT), Handler)
    print(f"browser service on 127.0.0.1:{PORT}", file=sys.stderr)
    srv.serve_forever(poll_interval=5)
