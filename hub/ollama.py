"""Local AI (Ollama) helpers for the hub: status pages for the TV and the AI actions.

Machines come from config "ai_machines": [{"name": "Arch laptop", "url": "http://127.0.0.1:11434"}, ...].
With none set, the hub's own Ollama (127.0.0.1:11434) is used if it answers. Optional "ai_default_model"
is what the "Load" button loads. Uses Ollama's HTTP API: /api/version, /api/tags, /api/ps, /api/generate.
"""
import json, os, time, urllib.request

BASE = os.environ.get("HUB_BASE", "/srv/roku-ai-hub")


def config():
    return json.load(open(os.path.join(BASE, "config.json"), encoding="utf-8"))


def machines(cfg=None):
    cfg = cfg or config()
    return cfg.get("ai_machines") or [{"name": cfg.get("server_name", "Hub"), "url": "http://127.0.0.1:11434"}]


def call(url, path, body=None, timeout=5):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url.rstrip("/") + path, data=data, method="POST" if data else "GET",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read() or b"{}")


def gb(n):
    return f"{n / 1e9:.1f} GB"


def machine_status(m):
    """{"name", "ok", "version", "models": [...], "loaded": [...]} for one Ollama machine."""
    try:
        version = call(m["url"], "/api/version").get("version", "?")
        models = call(m["url"], "/api/tags").get("models", [])
        loaded = call(m["url"], "/api/ps").get("models", [])
        return {"name": m["name"], "ok": True, "version": version, "models": models, "loaded": loaded}
    except Exception as e:
        return {"name": m["name"], "ok": False, "error": str(e)[:80], "models": [], "loaded": []}


def page(now_text, cfg=None):
    """The TV's "Local AI" detail page (button id screen:ai): one column per machine."""
    cols = []
    for m in machines(cfg)[:3]:
        s = machine_status(m)
        if not s["ok"]:
            cols.append({"heading": s["name"], "state": "bad",
                         "lines": ["Not answering.", s["error"], "", "Is Ollama running on that machine?"]})
            continue
        lines = [f"Ollama {s['version']}  ·  {len(s['models'])} models installed", "", "Loaded in memory now:"]
        if s["loaded"]:
            for x in s["loaded"]:
                where = "GPU" if x.get("size_vram") else "CPU"
                lines.append(f"   {x['name']}  {gb(x.get('size', 0))} ({where})")
        else:
            lines.append("   nothing (all memory free)")
        lines += ["", "Installed:"]
        for x in sorted(s["models"], key=lambda x: x.get("size", 0))[:12]:
            d = x.get("details", {})
            lines.append(f"   {x['name']}  {gb(x.get('size', 0))}  {d.get('parameter_size', '')}")
        cols.append({"heading": s["name"], "state": "ok", "lines": lines})
    return {"version": 1, "title": "Local AI", "updated": now_text,
            "subtitle": "Ollama on your machines. Load a model to make the first answer fast; unload to free memory.",
            "columns": cols, "footer": "Add machines in config.json: ai_machines = [{\"name\", \"url\"}]"}


def menu(cfg=None):
    """Default "Local AI" menu page (button id menu:ai) unless config.json defines menus.ai."""
    cfg = cfg or config()
    buttons = [{"id": "screen:ai", "label": "Models and status"}]
    if cfg.get("ai_default_model"):
        buttons.append({"id": "ai-load-default", "label": f"Load {cfg['ai_default_model']}"})
    buttons += [{"id": "ai-unload-all", "label": "Unload all models"},
                {"id": "ai-restart", "label": "Restart Ollama"}]
    return {"title": "Local AI", "buttons": buttons,
            "message": "Unloading frees the memory a model was using. Loading keeps it ready for 30 minutes."}


def unload_all(cfg=None):
    done = []
    for m in machines(cfg):
        try:
            for x in call(m["url"], "/api/ps").get("models", []):
                call(m["url"], "/api/generate", {"model": x["name"], "keep_alive": 0}, timeout=30)
                done.append(f"{x['name']} on {m['name']}")
        except Exception as e:
            done.append(f"{m['name']}: {e}")
    return done


def load(model, cfg=None, keep="30m"):
    m = machines(cfg)[0]
    t = time.time()
    call(m["url"], "/api/generate", {"model": model, "keep_alive": keep}, timeout=300)
    return f"{model} loaded on {m['name']} in {time.time() - t:.0f} s"
