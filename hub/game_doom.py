"""Starts and finds Doom for each TV: one barn_doom process per player (doom/barn_doom.c), on its own port. The TV talks
to that port directly. The game pauses when
its TV stops asking for pictures, and the process ends by itself after 15 minutes of that."""
import os, subprocess, threading, time

BASE = os.environ.get("HUB_BASE", "/srv/roku-ai-hub")
DOOM = os.path.join(BASE, "doom")
PORTS = range(8101, 8109)
_running = {}                     # player -> (process, port)
_lock = threading.Lock()


def start(ask):
    """ask: {"player"} and one of
      "look": true                  -> {"ok", "playing"}: is there a paused game to go back to?
      "episode": 1-4, "skill": 1-5  -> a new game: {"ok", "port"}
      neither                       -> back to the paused game: {"ok", "port"} (or a new one)"""
    player = str(ask.get("player", ""))[:80]
    num = lambda k, lo, hi, d: max(lo, min(hi, int(ask.get(k) or d)))
    exe = os.path.join(DOOM, "barn_doom")
    wad = os.path.join(DOOM, "barn", "freedoom1.wad")
    if not os.path.exists(wad):
        wad = os.path.join(DOOM, "freedoom1.wad")
    if not (os.path.exists(exe) and os.path.exists(wad)):
        return {"ok": False, "error": "Doom isn't built on the hub yet (hub/doom/build.sh)"}
    with _lock:
        for k in [k for k, (p, _) in _running.items() if p.poll() is not None]:
            del _running[k]
        if ask.get("look"):
            return {"ok": True, "playing": player in _running}
        if player in _running:
            p, port = _running[player]
            if not ask.get("episode"):
                return {"ok": True, "port": port}
            p.terminate()
            p.wait(5)
            del _running[player]
        used = [v[1] for v in _running.values()]
        for port in [x for x in PORTS if x not in used]:
            home = os.path.join(BASE, "state", f"doom-{port}")
            os.makedirs(home, exist_ok=True)
            with open(os.path.join(home, "log.txt"), "w") as log:
                p = subprocess.Popen([exe, str(port), "900", "72", "2", "-iwad", wad, "-warp", str(num("episode", 1, 4, 1)), "1",
                                      "-skill", str(num("skill", 1, 5, 2))], cwd=home, env=dict(os.environ, HOME=home),
                                     stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
            time.sleep(0.4)
            if p.poll() is None:
                _running[player] = (p, port)
                return {"ok": True, "port": port}
    return {"ok": False, "error": "all the Doom places are taken"}
