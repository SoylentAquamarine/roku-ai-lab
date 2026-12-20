#!/usr/bin/env python3
"""Claude plan usage for the TV's AI page. Runs on any computer where Claude Code is signed in.

  python claude_usage.py --hub http://HUB:8090 [--archive DIR] [--quiet]

What it does, every time it runs (schedule it every 15 minutes or so):
  1. Reads Claude Code's own sign-in (~/.claude/.credentials.json). Nothing new to log into.
  2. Asks Anthropic for the plan usage, the same query Claude Code's /usage uses:
       GET https://api.anthropic.com/api/oauth/usage
       Authorization: Bearer <token>, anthropic-beta: oauth-2025-04-20
     This is UNOFFICIAL (not a documented API), so it can stop working if Anthropic changes it.
     It spends no tokens and sends no prompt.
  3. Archives the full answer, one JSON line per reading, in <archive>/claude-usage-YYYY-MM.jsonl
     (default ~/ai-usage-archive). Keep this folder: it's the history for graphs later.
  4. Sends a summary to the hub (POST /api/ai-services/claude), which shows it on the Claude tile.
     Fields you set by hand on the hub (price, renewal date, notes) are kept.

It never refreshes or changes the sign-in itself (that could log Claude Code out). If the sign-in has
expired, it says so; using Claude Code once renews it.
"""
import argparse, json, os, platform, sys, urllib.request
from datetime import datetime, timezone

URL = "https://api.anthropic.com/api/oauth/usage"
NAMES = {"five_hour": "5-hour session", "seven_day": "Weekly (all models)", "seven_day_sonnet": "Weekly (Sonnet)",
         "seven_day_opus": "Weekly (Opus)"}


def creds():
    p = os.path.join(os.path.expanduser("~"), ".claude", ".credentials.json")
    return json.load(open(p, encoding="utf-8")).get("claudeAiOauth", {})


def when(iso):
    """'2026-12-20T22:00:00+00:00' -> 'Sun 5:00 PM' in local time."""
    try:
        t = datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone()
        return t.strftime("%a %I:%M %p").replace(" 0", " ")
    except (ValueError, AttributeError):
        return ""


def meters(data):
    """Usage meters from either answer shape: the flat keys (five_hour, seven_day, ...) or a "limits" list."""
    out = []
    for key, label in NAMES.items():
        v = data.get(key)
        if isinstance(v, dict) and v.get("utilization") is not None:
            out.append({"label": label, "used_pct": round(v["utilization"]), "resets": when(v.get("resets_at"))})
    for lim in data.get("limits") or []:
        if not isinstance(lim, dict):
            continue
        pct = lim.get("utilization", lim.get("utilization_pct"))
        if pct is None:
            continue
        label = lim.get("display_name") or lim.get("name") or lim.get("group") or "Limit"
        scope = lim.get("scope") if isinstance(lim.get("scope"), dict) else {}
        model = (scope.get("model") or {}).get("display_name") if isinstance(scope.get("model"), dict) else None
        if model:
            label = f"{label} ({model})"
        if not any(m["label"] == label for m in out):
            out.append({"label": label, "used_pct": round(pct), "resets": when(lim.get("resets_at"))})
    ex = data.get("extra_usage")
    if isinstance(ex, dict) and ex.get("is_enabled"):
        used, cap = ex.get("used_credits") or 0, ex.get("monthly_limit")
        if cap:
            out.append({"label": "Extra usage", "used_pct": round(100 * used / cap),
                        "resets": f"${used / 100:.2f} of ${cap / 100:.2f} this month"})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hub", default=os.environ.get("HUB_URL", ""))
    ap.add_argument("--archive", default=os.path.join(os.path.expanduser("~"), "ai-usage-archive"))
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    now = datetime.now(timezone.utc).astimezone()
    host = platform.node()
    c = creds()
    summary = {"name": "Claude", "provider": "Anthropic",
               "plan": (c.get("subscriptionType") or "unknown").capitalize(),
               "updated": now.strftime("%Y-%m-%d %H:%M"), "updated_by": f"claude_usage.py on {host}"}
    exp = (c.get("expiresAt") or 0) / 1000
    raw, error = None, ""
    if not c.get("accessToken"):
        error = "Claude Code isn't signed in on this computer"
    elif exp and exp < now.timestamp():
        error = "Claude Code sign-in has expired; use Claude Code once to renew it"
    else:
        req = urllib.request.Request(URL, headers={"Authorization": f"Bearer {c['accessToken']}",
                                                   "anthropic-beta": "oauth-2025-04-20",
                                                   "User-Agent": "roku-ai-hub claude_usage.py"})
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                raw = json.load(r)
        except Exception as e:
            error = f"usage query failed: {e}"[:200]
    os.makedirs(a.archive, exist_ok=True)
    with open(os.path.join(a.archive, f"claude-usage-{now:%Y-%m}.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"time": now.isoformat(timespec="seconds"), "plan": summary["plan"],
                            "tier": c.get("rateLimitTier"), "error": error or None, "usage": raw}) + "\n")
    if raw is not None:
        summary["usage"] = meters(raw)
        notes = []
        rows = (raw.get("seven_day_breakdown") or {}).get("rows") or []
        used = [f"{r.get('display_name')} {r.get('percent')}%" for r in rows if r.get("percent")]
        if used:
            notes.append("This week went to: " + ", ".join(used))
        summary["notes"] = notes + ["Live from Claude Code's sign-in (unofficial query).",
                                    f"History archived on {host}."]
    else:
        summary["notes"] = [error]
    if a.hub:
        req = urllib.request.Request(a.hub.rstrip("/") + "/api/ai-services/claude", data=json.dumps(summary).encode(),
                                     method="POST", headers={"Content-Type": "application/json"})
        try:
            urllib.request.urlopen(req, timeout=15).read()
        except Exception as e:
            error = (error + "; " if error else "") + f"couldn't reach the hub: {e}"
    if not a.quiet:
        for m in summary.get("usage", []):
            print(f"{m['label']:<22} {m['used_pct']:>3}%  {m['resets']}")
    if error:
        print(error, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
