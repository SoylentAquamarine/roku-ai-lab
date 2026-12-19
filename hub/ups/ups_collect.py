#!/usr/bin/env python3
"""roku-ai-hub: collect UPS readings every minute (a timer, as root) and build the TV's UPS screen.

Sources: the UPS on this laptop (read directly with ups_read.py) and any machine that reports in
with ups_push.py (state/ups/remote-<name>.json, e.g. a second PC).
Writes:  state/ups/history.jsonl   one row per UPS per minute (kept 30 days)
         state/ups/events.jsonl    power out/back, UPS unplugged/back, battery warnings
         state/ups/latest.json     newest full reading of each UPS
         www/roku/ups.json         the "UPS" detail page in the TV app (button id screen:ups)
Part of roku-ai-lab: hub/ups/ups_collect.py
"""
import json, os, sys, time
from datetime import datetime

BASE = os.environ.get("HUB_BASE", "/srv/roku-ai-hub")
DIR = f"{BASE}/state/ups"
CFG = json.load(open(f"{BASE}/config.json"))
LABELS = dict({"hp-laptop": "UPS on the hub", "batocera": "UPS on second machine"}, **CFG.get("ups_labels", {}))
KEEP_DAYS = 30
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ups_read


def val(v, *suffixes):
    for s in suffixes:
        for k, x in v.items():
            if k.endswith(s):
                return x
    return None


def scaled(x, div):
    return None if x is None else round(x / div, 1)


def summarize(dev):
    v = dev["values"]
    flag = lambda *s: bool(val(v, *s))
    return {
        "model": f"{dev.get('product', '').strip()}", "serial": dev.get("serial", ""),
        "usb_port": dev.get("usb_port", ""), "devnum": dev.get("devnum", ""),
        "charge": val(v, "PowerSummary.RemainingCapacity", "Battery.RemainingCapacity"),
        "warn_at": val(v, "WarningCapacityLimit"),
        "runtime_min": scaled(val(v, "RunTimeToEmpty"), 60),
        "load": val(v, "PercentLoad"),
        "in_v": scaled(val(v, "Input.Voltage"), 100), "in_hz": scaled(val(v, "Input.Frequency"), 100),
        "out_v": scaled(val(v, "Output.Voltage"), 100), "out_hz": scaled(val(v, "Output.Frequency"), 100),
        "batt_v": scaled(val(v, "Battery.Voltage"), 100), "batt_nominal": scaled(val(v, "ConfigVoltage"), 1e7),
        "low_xfer": scaled(val(v, "LowVoltageTransfer"), 1e7), "high_xfer": scaled(val(v, "HighVoltageTransfer"), 1e7),
        "on_mains": flag("ACPresent"), "charging": flag("PresentStatus.Charging"),
        "discharging": flag("PresentStatus.Discharging"), "full": flag("PresentStatus.FullyCharged"),
        "low_batt": flag("BelowRemainingCapacityLimit"), "replace": flag("NeedReplacement"),
        "overload": flag("Overload"), "overheat": flag("OverTemperature"), "fault": flag("InternalFailure"),
        "buck": flag("Buck"), "boost": flag("Boost"), "out_of_range": flag("VoltageOutOfRange"),
        "shutdown_soon": flag("ShutdownImminent"),
        "alarm": {1: "off", 2: "on", 3: "muted"}.get(val(v, "AudibleAlarmControl"), "unknown"),
    }


def gather():
    """{source: summary or None}. A remote reading older than 3 minutes counts as missing."""
    out = {}
    try:
        local = ups_read.read_all()
        out["hp-laptop"] = summarize(local["devices"][0]) if local["devices"] else None
    except Exception:
        out["hp-laptop"] = None
    for f in sorted(os.listdir(DIR)):
        if f.startswith("remote-") and f.endswith(".json"):
            name = f[7:-5]
            try:
                d = json.load(open(f"{DIR}/{f}"))
                fresh = time.time() - d.get("received", 0) < 180
                out[name] = summarize(d["devices"][0]) if fresh and d.get("devices") else None
            except (OSError, ValueError, KeyError, IndexError):
                out[name] = None
    return out


def append(name, row):
    with open(f"{DIR}/{name}", "a") as f:
        f.write(json.dumps(row) + "\n")


def load_rows(name, since):
    rows = []
    try:
        for line in open(f"{DIR}/{name}"):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("t", 0) >= since:
                rows.append(r)
    except OSError:
        pass
    return rows


def prune(name):
    """Once the file passes 4 MB, drop rows older than KEEP_DAYS."""
    p = f"{DIR}/{name}"
    try:
        if os.path.getsize(p) < 4_000_000:
            return
    except OSError:
        return
    keep = load_rows(name, time.time() - KEEP_DAYS * 86400)
    with open(p + ".tmp", "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in keep)
    os.replace(p + ".tmp", p)


def events_for(src, old, new, now):
    ev = []
    say = lambda text, level="warn": ev.append({"t": now, "src": src, "level": level, "text": text})
    if old is None and new is None:
        return ev
    if new is None:
        return say("UPS stopped answering (unplugged or USB dropped)") or ev
    if old is None:
        return say("UPS answering again", "ok") or ev
    if old["on_mains"] and not new["on_mains"]:
        say("Power out: running on battery", "bad")
    if not old["on_mains"] and new["on_mains"]:
        say("Power back", "ok")
    if new["devnum"] and old["devnum"] and new["devnum"] != old["devnum"]:
        say("USB reconnected since last reading")
    for key, text in (("low_batt", "Battery low"), ("replace", "Battery needs replacing"),
                      ("overload", "Overloaded"), ("overheat", "Overheating"), ("fault", "Internal fault"),
                      ("shutdown_soon", "Shutdown imminent")):
        if new[key] and not old[key]:
            say(text, "bad")
    return ev


def fmt(x, unit="", nd=0):
    if x is None:
        return "?"
    return f"{x:.{nd}f}{unit}" if isinstance(x, float) else f"{x}{unit}"


def status_text(s):
    if not s["on_mains"]:
        return "ON BATTERY", "bad"
    if s["fault"] or s["overload"] or s["overheat"] or s["replace"] or s["low_batt"]:
        return "On mains, needs attention", "warn"
    return ("On mains, fully charged" if s["full"] else "On mains, charging"), "ok"


def stats(rows):
    ok = [r for r in rows if r.get("ok")]
    if not rows:
        return None
    on_batt = sum(1 for r in ok if not r.get("on_mains"))
    outages, prev = 0, True
    for r in ok:
        if prev and not r.get("on_mains"):
            outages += 1
        prev = r.get("on_mains", True)
    num = lambda k: [r[k] for r in ok if r.get(k) is not None]
    loads, ins, charges = num("load"), num("in_v"), num("charge")
    devnums = [r.get("devnum") for r in ok if r.get("devnum")]
    reconnects = sum(1 for a, b in zip(devnums, devnums[1:]) if a != b)
    return {"readings": len(rows), "answered": round(100 * len(ok) / len(rows)), "outages": outages,
            "on_batt_min": on_batt, "reconnects": reconnects + (len(rows) - len(ok)),
            "load_avg": round(sum(loads) / len(loads)) if loads else None, "load_max": max(loads) if loads else None,
            "in_min": min(ins) if ins else None, "in_max": max(ins) if ins else None,
            "charge_min": min(charges) if charges else None}


def column(src, s, day, week):
    head = LABELS.get(src, src)
    if s is None:
        lines = ["Not answering right now.", "Check its USB cable and that the machine it's plugged into is on."]
        st = "bad"
    else:
        text, st = status_text(s)
        flags = [n for k, n in (("overload", "overload"), ("overheat", "overheat"), ("fault", "fault"),
                                ("out_of_range", "input out of range")) if s[k]]
        lines = [
            f"Status: {text}",
            f"Battery: {fmt(s['charge'], '%')}   (warns at {fmt(s['warn_at'], '%')})",
            f"Runtime left: {fmt(s['runtime_min'], ' min')}   Load: {fmt(s['load'], '%')}",
            f"Input: {fmt(s['in_v'], ' V', 1)}  {fmt(s['in_hz'], ' Hz', 1)}",
            f"Output: {fmt(s['out_v'], ' V', 1)}  {fmt(s['out_hz'], ' Hz', 1)}",
            f"Battery voltage: {fmt(s['batt_v'], ' V', 1)} (nominal {fmt(s['batt_nominal'], ' V')})",
        ]
        if s["low_xfer"] is not None:
            lines.append(f"Goes to battery below {fmt(s['low_xfer'], ' V')} / above {fmt(s['high_xfer'], ' V')}")
        lines += [
            f"Voltage correction: {'boosting' if s['boost'] else 'reducing' if s['buck'] else 'none'}",
            f"Problems: {', '.join(flags) if flags else 'none'}   Replace battery: {'YES' if s['replace'] else 'no'}",
            f"Beeper: {s['alarm']}   USB port {s['usb_port']}",
            f"{s['model']}  ·  serial {s['serial']}",
        ]
    for label, st_ in (("Last 24 h", day), ("Last 7 days", week)):
        if st_:
            lines.append(f"{label}: {st_['outages']} outages, {st_['on_batt_min']} min on battery, "
                         f"{st_['reconnects']} dropouts ({st_['answered']}% answered)")
            if label == "Last 24 h" and st_["load_avg"] is not None:
                lines.append(f"   load avg {st_['load_avg']}% max {st_['load_max']}%, input {fmt(st_['in_min'], ' V', 1)}"
                             f" to {fmt(st_['in_max'], ' V', 1)}, lowest charge {fmt(st_['charge_min'], '%')}")
    if st == "ok" and day and day["reconnects"]:
        st = "warn"
    return {"heading": head, "state": st, "lines": lines}


def main():
    os.makedirs(DIR, exist_ok=True)
    now = int(time.time())
    try:
        latest = json.load(open(f"{DIR}/latest.json"))
    except (OSError, ValueError):
        latest = {}
    current = gather()
    for src in set(latest) | set(current):
        new, old = current.get(src), latest.get(src)
        if src in latest:  # no events on a UPS's very first reading
            for e in events_for(src, old, new, now):
                append("events.jsonl", e)
        row = {"t": now, "src": src, "ok": new is not None}
        if new:
            row.update({k: new[k] for k in ("charge", "runtime_min", "load", "in_v", "out_v", "in_hz",
                                            "batt_v", "on_mains", "charging", "devnum")})
        append("history.jsonl", row)
    with open(f"{DIR}/.latest.tmp", "w") as f:
        json.dump(current, f)
    os.replace(f"{DIR}/.latest.tmp", f"{DIR}/latest.json")
    prune("history.jsonl")
    prune("events.jsonl")

    week = load_rows("history.jsonl", now - 7 * 86400)
    cols = []
    for src in sorted(current, key=lambda s: (s != "hp-laptop", s)):
        mine = [r for r in week if r["src"] == src]
        cols.append(column(src, current[src], stats([r for r in mine if r["t"] >= now - 86400]), stats(mine)))
    events = load_rows("events.jsonl", now - 7 * 86400)[-4:]
    first = load_rows("history.jsonl", 0)[:1]
    since = datetime.fromtimestamp(first[0]["t"]).strftime("%b %d %H:%M") if first else "now"
    footer = "Recent events: " + ("   ·   ".join(
        f"{datetime.fromtimestamp(e['t']).strftime('%a %H:%M')} {LABELS.get(e['src'], e['src'])}: {e['text']}"
        for e in reversed(events)) if events else "none yet")
    screen = {"version": 1, "title": "UPS", "updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
              "subtitle": f"Readings every minute since {since}", "columns": cols, "footer": footer}
    www = f"{BASE}/www/roku"
    with open(f"{www}/.ups.json.tmp", "w") as f:
        json.dump(screen, f, ensure_ascii=False, indent=1)
    os.replace(f"{www}/.ups.json.tmp", f"{www}/ups.json")


if __name__ == "__main__":
    main()
