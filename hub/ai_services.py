"""AI services page for the TV (button id menu:ai-services): paid AI subscriptions plus the local AI.

Each subscription is one JSON file in <HUB_BASE>/ai-services/<name>.json. Write it by hand, or let an AI agent
update its own file on a schedule (Claude writes claude.json, ChatGPT writes chatgpt.json, and so on):

{
  "name": "Claude",                       shown on the tile
  "provider": "Anthropic",
  "plan": "Max 5x",
  "price": "$100 / month",
  "renewal_date": "2027-01-05",           YYYY-MM-DD; the tile counts the days left
  "usage": [                              any number of meters
    {"label": "Weekly limit", "used_pct": 42, "resets": "Mon 9 AM"}
  ],
  "notes": ["Anything else worth seeing on the TV"],
  "updated": "2026-12-20 14:00",
  "updated_by": "claude"
}

Missing fields just show "not set". A tile turns yellow when renewal is 3 days away or a meter is at 80%,
red when renewal has passed or a meter is at 95%.
"""
import json, os, re
from datetime import date, datetime


def load(base):
    folder = os.path.join(base, "ai-services")
    subs = []
    try:
        names = sorted(n for n in os.listdir(folder) if n.endswith(".json"))
    except OSError:
        return subs
    for n in names:
        try:
            s = json.load(open(os.path.join(folder, n), encoding="utf-8"))
        except (OSError, ValueError):
            continue
        s["_slug"] = re.sub(r"[^a-z0-9-]+", "-", n[:-5].lower()).strip("-")
        subs.append(s)
    return subs


def days_left(s):
    try:
        return (datetime.strptime(s.get("renewal_date", ""), "%Y-%m-%d").date() - date.today()).days
    except ValueError:
        return None


def state(s):
    d = days_left(s)
    top = max([u.get("used_pct") or 0 for u in s.get("usage", [])] or [0])
    if (d is not None and d < 0) or top >= 95:
        return "bad"
    if (d is not None and d <= 3) or top >= 80:
        return "warn"
    return "ok"


def renew_text(s):
    d = days_left(s)
    if d is None:
        return "Renewal date not set"
    when = datetime.strptime(s["renewal_date"], "%Y-%m-%d").strftime("%b %d").replace(" 0", " ")
    if d < 0:
        return f"Renewal was {when}"
    return f"Renews {when} ({d} days)" if d != 1 else f"Renews {when} (tomorrow)"


def tile(s):
    parts = [renew_text(s)]
    for u in s.get("usage", [])[:1]:
        if u.get("used_pct") is not None:
            parts.append(f"{u['used_pct']}% used")
    return {"id": f"screen:ai-sub-{s['_slug']}", "label": s.get("name", s["_slug"]),
            "detail": "  ·  ".join(parts), "color": state(s)}


def page(s, stamp):
    plan = [f"Provider: {s.get('provider', 'not set')}", f"Plan: {s.get('plan', 'not set')}",
            f"Price: {s.get('price', 'not set')}", renew_text(s)]
    usage = []
    for u in s.get("usage", []):
        pct = u.get("used_pct")
        bar = ""
        if pct is not None:
            filled = max(0, min(20, round(pct / 5)))
            bar = "[" + "#" * filled + "-" * (20 - filled) + f"]  {pct}%"
        usage += [u.get("label", "Usage"), f"   {bar or 'not set'}"]
        if u.get("resets"):
            usage.append(f"   Resets: {u['resets']}")
        usage.append("")
    notes = list(s.get("notes", []))
    notes += ["", f"Updated: {s.get('updated', 'never')}", f"By: {s.get('updated_by', 'unknown')}"]
    return {"title": s.get("name", s["_slug"]), "subtitle": s.get("provider", ""), "updated": stamp,
            "columns": [{"heading": "Plan", "state": state(s), "lines": plan},
                        {"heading": "Usage", "state": state(s), "lines": usage or ["No usage reported yet."]},
                        {"heading": "Notes", "state": "ok", "lines": notes}],
            "footer": "Each AI service updates its own file in the hub's ai-services folder."}


def menu(subs, local_detail):
    buttons = [tile(s) for s in subs]
    buttons.append({"id": "menu:ai", "label": "Local AI", "detail": local_detail})
    return {"title": "AI", "buttons": buttons}
