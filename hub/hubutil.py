"""Small helpers shared by the hub's actions (actions/*.py)."""
import json, os, socket, struct, time, urllib.parse, urllib.request

BASE = os.environ.get("HUB_BASE", "/srv/roku-ai-hub")
STATE = os.path.join(BASE, "state")


def config():
    return json.load(open(os.path.join(BASE, "config.json"), encoding="utf-8"))


def set_state(name, value):
    os.makedirs(STATE, exist_ok=True)
    with open(os.path.join(STATE, name), "w", encoding="utf-8") as f:
        f.write(value)


def now_text():
    return time.strftime("%I:%M %p").lstrip("0")


def ha_hook(name):
    """Fire a Home Assistant webhook from config "ha_webhooks" (light scenes etc.). Empty = not set up."""
    url = config().get("ha_webhooks", {}).get(name, "")
    if not url:
        return f"Lights: not connected yet ({name})"
    try:
        urllib.request.urlopen(urllib.request.Request(url, data=b"{}", method="POST",
                               headers={"Content-Type": "application/json"}), timeout=10)
        return f"Lights: {name} sent to Home Assistant"
    except Exception as e:
        return f"Lights: Home Assistant didn't answer ({e})"


def wake_tv(room):
    """Turn on a room's Roku (config "rokus") and open the display app on that room's screen."""
    cfg = config()
    ip = cfg.get("rokus", {}).get(room, "")
    if not ip:
        raise SystemExit(f"No Roku address set for {room} in config.json")
    ecp = f"http://{ip}:8060"
    post = lambda path: urllib.request.urlopen(urllib.request.Request(ecp + path, data=b"", method="POST"), timeout=8)
    post("/keypress/PowerOn")
    time.sleep(8)
    post("/launch/dev?" + urllib.parse.urlencode({"server": cfg["hub_url"], "screen": room}))
    return f"{room} TV on"


def lookup_local(name, wait=1.5, tries=3):
    """IPv4 address of a "something.local" name, or "" if nobody answers. Asks the network directly (multicast DNS),
    so a device can be found by name even when this computer has no mDNS service set up (no avahi / resolved)."""
    want = name.rstrip(".").lower()
    q = struct.pack(">6H", 0, 0, 1, 0, 0, 0)
    q += b"".join(bytes([len(p)]) + p.encode() for p in want.split(".")) + b"\0" + struct.pack(">2H", 1, 0x8001)

    def read_name(d, i):
        out, end, hops = [], None, 0
        while d[i]:
            if d[i] >= 0xC0:                       # a pointer to a name earlier in the packet
                end = end or i + 2
                i = (d[i] & 0x3F) << 8 | d[i + 1]
                hops += 1
                if hops > 20:
                    raise ValueError("bad name")
                continue
            out.append(d[i + 1:i + 1 + d[i]].decode("utf-8", "replace"))
            i += d[i] + 1
        return ".".join(out).lower(), end or i + 1

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 255)
        for _ in range(tries):
            s.sendto(q, ("224.0.0.251", 5353))
            stop = time.time() + wait
            while time.time() < stop:
                s.settimeout(max(0.05, stop - time.time()))
                try:
                    d = s.recv(4096)
                    nq, na, nn, nx = struct.unpack(">4H", d[4:12])
                    i = 12
                    for _ in range(nq):
                        i = read_name(d, i)[1] + 4
                    for _ in range(na + nn + nx):
                        who, i = read_name(d, i)
                        kind, _cls, _ttl, size = struct.unpack(">2HIH", d[i:i + 10])
                        i += 10
                        if who == want and kind == 1 and size == 4:
                            return socket.inet_ntoa(d[i:i + 4])
                        i += size
                except socket.timeout:
                    break
                except (IndexError, ValueError, struct.error):
                    continue
    return ""
