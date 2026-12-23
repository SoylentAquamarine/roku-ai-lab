"""Games that run on the hub, shared by every TV (and phone) in the house. Used by hub_server.py.

POST /api/games/<game>/<cmd>   {"player": <id of the TV or phone>, "name": "Living Room", ...} -> that player's view
  join, view, leave
  act    {"choice": <id from the view>, "key": <the view's key>}   (a stale key is ignored)

Several-player games (rpg, trivia, goats) are played at tables. A player first gets the front desk: play now, create a
lobby, or join one. In a lobby everyone sees who's there and the one who made it starts the game. Those views have
"lobby": true and look like a story screen. After the start, the views come from the game itself.
Open lobbies are also written to state/lobbies.json, so update_status.py can put a "Join" tile on every TV.
Other games: decks (game_cards.py), chess (game_chess.py, not on the menus). All in memory: nothing is saved.
"""
import json, os, re, threading, time

BASE = os.environ.get("HUB_BASE", "/srv/roku-ai-hub")
refresh_screens = lambda: None          # hub_server.py puts its own "rebuild the screens" here

TABLE_GAMES = {
    "rpg": ("Cluck and Dagger", "Set off alone, or gather a party first: everyone in the lobby goes on the same adventure."),
    "trivia": ("Pecking Order", "Play alone, or gather in a lobby and see who tops the pecking order."),
    "goats": ("Crazy Goats", "Play against the farm animals, or gather in a lobby. Farm animals fill the empty chairs."),
}
WHERE = {"rpg": "Games, Play Together", "trivia": "Games, Play Together", "goats": "Games, Card Games"}
PICS = ["farm-11", "farm-9", "farm-0", "farm-1", "farm-10", "farm-8", "farm-6", "farm-3"]
QUIET = 20                              # seconds without a word: gone from a lobby
FORGET = 600                            # a started game nobody plays any more

_single, _tables, _count = {}, {}, 0
_lock = threading.RLock()


def new_game(name):
    if name == "rpg":
        from game_rpg import Adventure as G
    elif name == "trivia":
        from game_trivia import Trivia as G
    elif name == "goats":
        from game_cards import CrazyGoats as G
    elif name == "decks":
        from game_cards import Decks as G
    elif name == "chess":
        from game_chess import Chess as G
    else:
        return None
    return G()


class Table:
    def __init__(self, game, open_):
        global _count
        _count += 1
        self.id, self.game, self.open, self.started = str(_count), game, open_, False
        self.members, self.inst, self.used, self.serial = {}, None, time.time(), 0

    def add(self, pid, name):
        used, nick, n = {m["name"] for m in self.members.values()}, name, 2
        while nick in used:
            nick, n = f"{name} {n}", n + 1
        self.members[pid] = {"name": nick, "seen": time.time()}
        self.serial += 1

    @property
    def host(self):
        return next(iter(self.members), None)

    def host_name(self):
        return self.members[self.host]["name"] if self.members else "?"

    def start(self):
        self.started, self.inst = True, new_game(self.game)
        for pid, m in self.members.items():
            self.inst.touch(pid, m["name"])
        if hasattr(self.inst, "begin"):
            self.inst.begin()


def announce():
    """Tell the other TVs which lobbies are open (their next refresh shows a Join tile)."""
    data = [{"game": t.game, "title": TABLE_GAMES[t.game][0], "host": t.host_name(), "players": len(t.members)}
            for t in _tables.values() if t.open and not t.started and t.members]
    path = os.path.join(BASE, "state", "lobbies.json")
    try:
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump({"time": time.time(), "lobbies": data}, f)
        os.replace(path + ".tmp", path)
    except OSError:
        return
    threading.Thread(target=refresh_screens, daemon=True).start()


def tidy(now):
    changed = False
    for t in list(_tables.values()):
        if not t.started:
            for pid in [p for p, m in t.members.items() if now - m["seen"] > QUIET]:
                del t.members[pid]
                t.serial += 1
                changed = True
        if not t.members or now - t.used > FORGET:
            del _tables[t.id]
            changed = changed or (t.open and not t.started)
    if changed:
        announce()


def table_of(game, pid):
    return next((t for t in _tables.values() if t.game == game and pid in t.members), None)


def story(status, scene, key, choices, players=(), wait="", log=""):
    return {"lobby": True, "title": "", "status": status, "scene": scene, "log": log, "wait": wait, "seconds": 0, "key": key,
            "players": list(players), "foes": [], "choices": [{"id": i, "label": l} for i, l in choices]}


def desk_choices(game):
    out = []
    for t in _tables.values():
        if t.game == game and t.open and t.members:
            n = len(t.members)
            here = f"{n} here" if not t.started else "already playing"
            out.append((f"join-{t.id}", f"Join {t.host_name()} ({here})"))
    return out[:4] + [("solo", "Play now"), ("create", "Create a lobby")]


def desk(game):
    choices = desk_choices(game)
    waiting = [c for c in choices if c[0].startswith("join")]
    text = TABLE_GAMES[game][1]
    if waiting:
        text = "Somebody is waiting for you! Join them, or start your own.\n\n" + text
    return story("How do you want to play?", text, "desk-" + ",".join(c[0] + c[1] for c in choices), choices)


def lobby(t, pid):
    mine = pid == t.host
    people = [{"name": "You" if p == pid else m["name"], "detail": "made this lobby" if i == 0 else "ready", "pic": PICS[i % len(PICS)],
               "hp": 0, "max": 0, "you": p == pid, "turn": i == 0} for i, (p, m) in enumerate(t.members.items())]
    text = (f"The lobby is open. On another Roku, press the Join tile on the home screen, or go to {WHERE[t.game]}, "
            f"{TABLE_GAMES[t.game][0]}. On a phone, open the hub's /play/ page.")
    if mine:
        n = len(t.members)
        go = "Start the game" if n > 1 else "Start without waiting"
        return story(f"Your lobby   ·   {n} player{'s' if n > 1 else ''}", text, f"lobby-{t.id}-{t.host}-{n > 1}", [("start", go)], people)
    return story(f"{t.host_name()}'s lobby   ·   {len(t.members)} players", text, f"lobby-{t.id}-wait", [], people,
                 wait=f"Waiting for {t.host_name()} to start the game...")


def at_table(game, cmd, pid, name, choice, key):
    now = time.time()
    with _lock:
        tidy(now)
        t = table_of(game, pid)
        if cmd == "leave":
            if t:
                was_open = t.open and not t.started
                del t.members[pid]
                t.serial += 1
                if t.started:
                    t.inst.leave(pid)
                if not t.members:
                    del _tables[t.id]
                if was_open:
                    announce()
            return {"ok": True}
        if t is None:
            if cmd == "act" and key == desk(game)["key"] and choice in [c[0] for c in desk_choices(game)]:
                if choice.startswith("join-"):
                    t = _tables[choice[5:]]
                    t.add(pid, name)
                    if t.started:
                        t.inst.touch(pid, t.members[pid]["name"])
                    else:
                        announce()
                else:
                    t = Table(game, open_=choice == "create")
                    t.add(pid, name)
                    _tables[t.id] = t
                    if choice == "solo":
                        t.start()
                    else:
                        announce()
            else:
                return desk(game)
        elif not t.started:
            t.members[pid]["seen"] = now
            if cmd == "act" and choice == "start" and pid == t.host and key == lobby(t, pid)["key"]:
                t.start()
                announce()
        else:
            t.members[pid]["seen"] = now
            t.used = now
            with t.inst.lock:
                t.inst.touch(pid, t.members[pid]["name"])
                if cmd == "act":
                    t.inst.act(pid, choice, key)
                return t.inst.view(pid)
        t.used = now
        return t.inst.view(pid) if t.started else lobby(t, pid)


def handle(name, cmd, body):
    """Returns (HTTP code, JSON object)."""
    if cmd not in ("join", "view", "act", "leave"):
        return 404, {"ok": False, "error": "no such command"}
    pid = str(body.get("player", ""))[:80]
    if not pid:
        return 400, {"ok": False, "error": "no player id"}
    nick = re.sub(r"[^\w .'-]", "", str(body.get("name", ""))).strip()[:16] or "Player"
    choice, key = str(body.get("choice", ""))[:40], str(body.get("key", ""))
    if name in TABLE_GAMES:
        return 200, at_table(name, cmd, pid, nick, choice, key)
    with _lock:
        if name not in _single:
            g = new_game(name)
            if g is None:
                return 404, {"ok": False, "error": "no such game"}
            _single[name] = g
        g = _single[name]
    if cmd == "leave":
        g.leave(pid)
        return 200, {"ok": True}
    with g.lock:
        g.touch(pid, nick)
        if cmd == "act":
            g.act(pid, choice, key)
        return 200, g.view(pid)


try:                                    # nobody is waiting when the hub has just started
    os.remove(os.path.join(BASE, "state", "lobbies.json"))
except OSError:
    pass
