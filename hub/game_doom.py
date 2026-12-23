"""Starts and finds Doom for each TV: one barn_doom process per player (doom/barn_doom.c), on its own port. The TV talks
to that port directly. The game pauses when
its TV stops asking for pictures, and the process ends by itself after 15 minutes of that."""
import os, subprocess, threading, time

BASE = os.environ.get("HUB_BASE", "/srv/roku-ai-hub")
DOOM = os.path.join(BASE, "doom")
PORTS = range(8101, 8109)
_running = {}                     # player -> (process, port)
_lock = threading.Lock()


def start(player, episode=1, level=1, skill=2):
    """Returns {"ok", "port"}: this player's running game, or a new one."""
    exe = os.path.join(DOOM, "barn_doom")
    wad = os.path.join(DOOM, "barn", "freedoom1.wad")
    if not os.path.exists(wad):
        wad = os.path.join(DOOM, "freedoom1.wad")
    if not (os.path.exists(exe) and os.path.exists(wad)):
        return {"ok": False, "error": "Doom isn't built on the hub yet (hub/doom/build.sh)"}
    with _lock:
        for k in [k for k, (p, _) in _running.items() if p.poll() is not None]:
            del _running[k]
        if player in _running:
            return {"ok": True, "port": _running[player][1]}
        free = [x for x in PORTS if x not in [v[1] for v in _running.values()]]
        for port in free:
            home = os.path.join(BASE, "state", f"doom-{port}")
            os.makedirs(home, exist_ok=True)
            p = subprocess.Popen([exe, str(port), "900", "72", "2", "-iwad", wad, "-warp", str(episode), str(level), "-skill", str(skill)],
                                 cwd=home, env=dict(os.environ, HOME=home), stdin=subprocess.DEVNULL,
                                 stdout=open(os.path.join(home, "log.txt"), "w"), stderr=subprocess.STDOUT)
            time.sleep(0.4)
            if p.poll() is None:
                _running[player] = (p, port)
                return {"ok": True, "port": port}
    return {"ok": False, "error": "all the Doom places are taken"}
