"""Card games for several TVs, and the choice of deck. Used by game_hub.py.

Crazy Goats is crazy eights: match the suit or the number, eights are wild, first one out of cards wins the round.
Empty chairs are filled by farm animals, so one person can play too."""
import os, random, threading, time

BASE = os.environ.get("HUB_BASE", "/srv/roku-ai-hub")
DECKS = [("classic", "Classic", "The traditional look"), ("barnyard", "Barnyard", "Farm animals on the picture cards"),
         ("bigprint", "Big Print", "One huge number, easy from the couch"), ("fourcolor", "Four Colour", "Big print, a colour for every suit")]
SUITS = {"S": "Spades", "H": "Hearts", "D": "Diamonds", "C": "Clubs"}
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
AWAY, SLOW, THINK = 15, 60, 1.6


def chosen_deck():
    try:
        d = open(os.path.join(BASE, "state", "deck")).read().strip()
    except OSError:
        d = ""
    return d if d in [x[0] for x in DECKS] else "barnyard"


class Decks:
    """The "Choose the deck" screen. The choice is kept in state/deck and used by every card game on every TV."""

    def __init__(self):
        self.lock = threading.RLock()

    def touch(self, pid, name):
        pass

    def leave(self, pid):
        pass

    def act(self, pid, choice, key):
        if choice in [d[0] for d in DECKS]:
            with open(os.path.join(BASE, "state", "deck"), "w") as f:
                f.write(choice)
            import game_hub
            game_hub.refresh_screens()

    def view(self, pid):
        return {"deck": chosen_deck(), "decks": [{"id": i, "name": n, "about": a} for i, n, a in DECKS]}


def suit(c):
    return c[-1]


def rank(c):
    return c[:-1]


def points(c):
    return 50 if rank(c) == "8" else 10 if rank(c) in ("J", "Q", "K") else 1 if rank(c) == "A" else int(rank(c))


class CrazyGoats:
    title = "Crazy Goats"
    BOTS = [("Billy", "farm-9"), ("Dottie", "farm-10"), ("Rosie", "farm-8")]
    PICS = ["farm-11", "farm-1", "farm-0", "farm-6"]

    def __init__(self):
        self.lock = threading.RLock()
        self.people = {}                       # id -> {"name", "seen"}
        self.score = {}
        self.serial = 0
        self.lobby()                           # (the lobby on the TV is game_hub.py's; here it only means "not dealt yet")

    def lobby(self):
        self.phase, self.seats, self.hands, self.log = "lobby", [], {}, []
        self.stock, self.pile, self.suit, self.turn, self.drew = [], [], "", 0, False
        self.since = time.time()
        self.serial += 1

    # ---------- people ----------
    def touch(self, pid, name):
        now = time.time()
        for k in [k for k, p in self.people.items() if now - p["seen"] > 120 and k != pid]:
            self.gone(k)
        if pid not in self.people:
            used, nick, n = {p["name"] for p in self.people.values()}, name, 2
            while nick in used:
                nick, n = f"{name} {n}", n + 1
            self.people[pid] = {"name": nick, "seen": now}
            self.score.setdefault(pid, 0)
            self.serial += 1
        self.people[pid]["seen"] = now
        self.advance(now)

    def gone(self, pid):
        self.people.pop(pid, None)
        self.score.pop(pid, None)
        if not any(s in self.people for s in self.seats) and self.phase != "lobby":
            self.score = {k: 0 for k in self.people}
            self.lobby()
        if pid in self.seats:                 # a farm animal takes over the hand
            i = self.seats.index(pid)
            free = next(b for b in range(4) if f"bot{b}" not in self.seats)
            bot = f"bot{free}"
            self.seats[i] = bot
            self.hands[bot] = self.hands.pop(pid)
            self.score.setdefault(bot, 0)
        self.serial += 1

    def leave(self, pid):
        with self.lock:
            self.gone(pid)

    def name(self, s):
        if s in self.people:
            return self.people[s]["name"]
        return self.BOTS[int(s[3:]) % 3][0] if s.startswith("bot") else "?"

    def pic(self, i, s):
        return self.BOTS[int(s[3:]) % 3][1] if s.startswith("bot") else self.PICS[i % 4]

    # ---------- the game ----------
    def begin(self):
        self.deal()

    def deal(self):
        self.seats = [p for p in self.people][:4]
        b = 0
        while len(self.seats) < max(3, min(4, len(self.people))):
            self.seats.append(f"bot{b}")
            self.score.setdefault(f"bot{b}", 0)
            b += 1
        cards = [r + s for s in SUITS for r in RANKS]
        random.shuffle(cards)
        self.hands = {s: sorted([cards.pop() for _ in range(5)], key=self.order) for s in self.seats}
        first = next(c for c in cards if rank(c) != "8")
        cards.remove(first)
        self.pile, self.stock, self.suit = [first], cards, suit(first)
        self.phase, self.drew, self.log = "play", False, []
        self.turn = random.randrange(len(self.seats))
        self.since = time.time()
        self.serial += 1

    @staticmethod
    def order(c):
        return ("SHCD".index(suit(c)), RANKS.index(rank(c)))

    def fits(self, c):
        return rank(c) == "8" or suit(c) == self.suit or rank(c) == rank(self.pile[-1])

    def note(self, t):
        self.log = (self.log + [t])[-5:]

    def next_turn(self):
        self.turn = (self.turn + 1) % len(self.seats)
        self.drew = False
        self.since = time.time()
        self.serial += 1

    def play(self, s, c, wild=None):
        self.hands[s].remove(c)
        self.pile.append(c)
        self.suit = wild or suit(c)
        self.note(f"{self.name(s)} plays {rank(c)} of {SUITS[suit(c)]}" + (f" and calls {SUITS[wild]}" if wild else ""))
        if not self.hands[s]:
            won = sum(points(x) for h in self.hands.values() for x in h)
            self.score[s] = self.score.get(s, 0) + won
            self.phase, self.winner, self.won = "end", s, won
            self.since = time.time()
            self.serial += 1
        elif len(self.hands[s]) == 1:
            self.note(f"{self.name(s)} has one card left!")
            self.next_turn()
        else:
            self.next_turn()

    def draw(self, s):
        if not self.stock and len(self.pile) > 1:
            self.stock, self.pile = self.pile[:-1], self.pile[-1:]
            random.shuffle(self.stock)
        self.drew = True
        self.since = time.time()
        self.serial += 1
        if not self.stock:
            self.note(f"{self.name(s)} passes")
            self.next_turn()
            return
        c = self.stock.pop()
        self.hands[s] = sorted(self.hands[s] + [c], key=self.order)
        self.note(f"{self.name(s)} draws a card")
        if not self.fits(c):
            self.next_turn()

    def robot(self, s):
        h = self.hands[s]
        count = {x: sum(suit(c) == x and rank(c) != "8" for c in h) for x in SUITS}
        plain = [c for c in h if self.fits(c) and rank(c) != "8"]
        if plain:
            self.play(s, max(plain, key=lambda c: (count[suit(c)], points(c))))
        elif any(rank(c) == "8" for c in h):
            self.play(s, next(c for c in h if rank(c) == "8"), max(count, key=count.get))
        elif not self.drew:
            self.draw(s)
        else:
            self.next_turn()

    def advance(self, now):
        if self.phase != "play":
            return
        s = self.seats[self.turn]
        wait = THINK if s.startswith("bot") else SLOW if now - self.people[s]["seen"] < AWAY else 3
        if now - self.since > wait:
            self.wild = None
            self.robot(s)

    wild = None                                # an eight waiting for its suit

    def act(self, pid, choice, key):
        if key != self.key(pid) or choice not in [c[0] for c in self.choices(pid)] + [f"card{i}" for i in self.playable(pid)]:
            return
        if choice in ("start", "again"):
            self.wild = None
            self.deal()
        elif choice.startswith("card"):
            c = self.hands[pid][int(choice[4:])]
            if rank(c) == "8" and len(self.hands[pid]) > 1:
                self.wild = c
                self.serial += 1
            else:
                self.play(pid, c)
        elif choice.startswith("suit"):
            c, self.wild = self.wild, None
            self.play(pid, c, choice[4:])
        elif choice == "draw":
            self.draw(pid)
        elif choice == "pass":
            self.note(f"{self.name(pid)} passes")
            self.next_turn()

    def my_turn(self, pid):
        return self.phase == "play" and pid in self.seats and self.seats[self.turn] == pid

    def playable(self, pid):
        if not self.my_turn(pid) or self.wild:
            return []
        return [i for i, c in enumerate(self.hands[pid]) if self.fits(c)]

    def choices(self, pid):
        if self.phase == "lobby":
            return [("start", "Deal the cards")]
        if self.phase == "end":
            return [("again", "Next round")]
        if not self.my_turn(pid):
            return []
        if self.wild:
            return [(f"suit{k}", v) for k, v in SUITS.items()]
        return [("pass", "Pass")] if self.drew else [("draw", "Draw a card")]

    def key(self, pid):
        mine = ",".join(self.hands.get(pid, []))
        return f"{self.serial if self.my_turn(pid) or self.phase != 'play' else 'wait'}-{self.phase}-{mine}"

    def view(self, pid):
        seated = pid in self.seats
        if self.phase == "lobby":
            who = ", ".join(p["name"] for p in self.people.values())
            status = f"At the table: {who}. Other TVs can join now."
        elif self.phase == "end":
            status = f"{self.name(self.winner)} is out of cards: +{self.won} points!"
        elif self.wild and self.my_turn(pid):
            status = "Eight! Which suit do you call?"
        elif self.my_turn(pid):
            status = f"Your turn. Match {SUITS[self.suit]} or a {rank(self.pile[-1])}, or play an eight"
        else:
            status = f"{self.name(self.seats[self.turn])}'s turn. {SUITS[self.suit]} or {rank(self.pile[-1])}"
            if not seated:
                status = "You're in from the next round. " + status
        seats = self.seats or list(self.people)[:4]
        return {"title": self.title, "status": status, "table": self.pile[-1:], "stock": len(self.stock), "log": "\n".join(self.log),
                "players": [{"name": "You" if s == pid else self.name(s), "pic": self.pic(i, s), "count": len(self.hands.get(s, [])),
                             "points": self.score.get(s, 0), "turn": self.phase == "play" and i == self.turn, "you": s == pid}
                            for i, s in enumerate(seats)],
                "hand": self.hands.get(pid, []), "play": self.playable(pid), "key": self.key(pid),
                "choices": [{"id": i, "label": l} for i, l in self.choices(pid)]}
