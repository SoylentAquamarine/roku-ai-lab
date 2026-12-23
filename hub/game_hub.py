"""Games that run on the hub, shared by every TV (and phone) in the house. Used by hub_server.py.

POST /api/games/<game>/<cmd>   {"player": <id of the TV or phone>, "name": "Living Room", ...} -> that player's view
  join, view, leave
  act    {"choice": <id from the view>, "key": <the view's key>}   (a stale key is ignored)
Games: rpg (game_rpg.py), trivia (game_trivia.py), chess (game_chess.py), goats and decks (game_cards.py). All in memory: nothing is saved.
"""
import re

_games = {}
refresh_screens = lambda: None          # hub_server.py puts its own "rebuild the screens" here


def game(name):
    if name not in _games:
        if name == "rpg":
            from game_rpg import Adventure as G
        elif name == "trivia":
            from game_trivia import Trivia as G
        elif name == "chess":
            from game_chess import Chess as G
        elif name == "goats":
            from game_cards import CrazyGoats as G
        elif name == "decks":
            from game_cards import Decks as G
        else:
            return None
        _games[name] = G()
    return _games[name]


def handle(name, cmd, body):
    """Returns (HTTP code, JSON object)."""
    g = game(name)
    if g is None or cmd not in ("join", "view", "act", "leave"):
        return 404, {"ok": False, "error": "no such game"}
    pid = str(body.get("player", ""))[:80]
    if not pid:
        return 400, {"ok": False, "error": "no player id"}
    nick = re.sub(r"[^\w .'-]", "", str(body.get("name", ""))).strip()[:16] or "Player"
    if cmd == "leave":
        g.leave(pid)
        return 200, {"ok": True}
    with g.lock:
        g.touch(pid, nick)
        if cmd == "act":
            g.act(pid, str(body.get("choice", ""))[:40], str(body.get("key", "")))
        return 200, g.view(pid)
