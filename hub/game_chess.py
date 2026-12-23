"""Chess for the TV: the rules, a small computer player, and the "chess" game for game_hub.py.
Play the hub (easy / medium / hard) or another TV. Nothing is saved to disk.
Board: a list of 64 letters, a8 first; capitals are white, "." is empty."""
import random, threading, time

START = "rnbqkbnrpppppppp" + "." * 32 + "PPPPPPPPRNBQKBNR"
KNIGHT = [(1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1)]
DIAG = [(1, 1), (1, -1), (-1, 1), (-1, -1)]
STRAIGHT = [(1, 0), (-1, 0), (0, 1), (0, -1)]
VALUE = {"P": 100, "N": 320, "B": 330, "R": 500, "Q": 900, "K": 20000}


def _rays(dirs, far):
    table = []
    for sq in range(64):
        r, c = divmod(sq, 8)
        rays = []
        for dc, dr in dirs:
            ray = []
            for k in range(1, far + 1):
                rr, cc = r + dr * k, c + dc * k
                if not (0 <= rr < 8 and 0 <= cc < 8):
                    break
                ray.append(rr * 8 + cc)
            if ray:
                rays.append(tuple(ray))
        table.append(tuple(rays))
    return table


R_DIAG, R_STR, R_KN, R_KING = _rays(DIAG, 7), _rays(STRAIGHT, 7), _rays(KNIGHT, 1), _rays(DIAG + STRAIGHT, 1)
MOVES = {"N": R_KN, "B": R_DIAG, "R": R_STR, "Q": [a + b for a, b in zip(R_DIAG, R_STR)], "K": R_KING}


def name(sq):
    return "abcdefgh"[sq % 8] + str(8 - sq // 8)


def square(text):
    return "abcdefgh".index(text[0]) + (8 - int(text[1])) * 8


class Position:
    __slots__ = ("b", "white", "castle", "ep")

    def __init__(self, b=None, white=True, castle="KQkq", ep=-1):
        self.b = list(b or START)
        self.white, self.castle, self.ep = white, castle, ep

    def attacked(self, sq, by_white):
        """Is the square attacked by that side?"""
        b = self.b
        n, k, p = ("N", "K", "P") if by_white else ("n", "k", "p")
        bq, rq = ("BQ", "RQ") if by_white else ("bq", "rq")
        for (t,) in R_KN[sq]:
            if b[t] == n:
                return True
        for (t,) in R_KING[sq]:
            if b[t] == k:
                return True
        c, back = sq % 8, 8 if by_white else -8
        for dc in (-1, 1):
            t = sq + back + dc
            if 0 <= c + dc < 8 and 0 <= t < 64 and b[t] == p:
                return True
        for rays, who in ((R_DIAG, bq), (R_STR, rq)):
            for ray in rays[sq]:
                for t in ray:
                    if b[t] != ".":
                        if b[t] in who:
                            return True
                        break
        return False

    def in_check(self, white=None):
        white = self.white if white is None else white
        return self.attacked(self.b.index("K" if white else "k"), not white)

    def pseudo(self, captures=False):
        """Moves (from, to, promotion) that may still leave the king in check."""
        b, white, out = self.b, self.white, []
        step, home, last = (-8, 6, 0) if white else (8, 1, 7)
        for sq in range(64):
            p = b[sq]
            if p == "." or p.isupper() != white:
                continue
            kind = p.upper()
            if kind == "P":
                r, c = divmod(sq, 8)
                goals = []
                if b[sq + step] == ".":
                    if not captures or r + step // 8 == last:
                        goals.append(sq + step)
                    if r == home and b[sq + 2 * step] == "." and not captures:
                        goals.append(sq + 2 * step)
                for dc in (-1, 1):
                    if 0 <= c + dc < 8:
                        t = sq + step + dc
                        if t == self.ep or (b[t] != "." and b[t].isupper() != white):
                            goals.append(t)
                for t in goals:
                    if t // 8 == last:
                        out += [(sq, t, x) for x in "QRBN"]
                    else:
                        out.append((sq, t, ""))
                continue
            for ray in MOVES[kind][sq]:
                for t in ray:
                    q = b[t]
                    if q == ".":
                        if not captures:
                            out.append((sq, t, ""))
                        continue
                    if q.isupper() != white:
                        out.append((sq, t, ""))
                    break
            if kind == "K" and not captures:
                row = 56 if white else 0
                if sq == row + 4 and not self.attacked(sq, not white):
                    if ("K" if white else "k") in self.castle and b[row + 5] == b[row + 6] == "." \
                            and not self.attacked(row + 5, not white):
                        out.append((sq, row + 6, ""))
                    if ("Q" if white else "q") in self.castle and b[row + 1] == b[row + 2] == b[row + 3] == "." \
                            and not self.attacked(row + 3, not white):
                        out.append((sq, row + 2, ""))
        return out

    def after(self, mv):
        """The position after a move (the move isn't checked)."""
        a, t, promo = mv
        n = Position(self.b, not self.white, self.castle, -1)
        b, p = n.b, self.b[a]
        b[a], b[t] = ".", p
        if p in "Pp":
            if t == self.ep:
                b[t + (8 if p == "P" else -8)] = "."
            if abs(t - a) == 16:
                n.ep = (a + t) // 2
            if promo:
                b[t] = promo if p == "P" else promo.lower()
        elif p in "Kk" and abs(t - a) == 2:
            rook, to = (t + 1, t - 1) if t > a else (t - 2, t + 1)
            b[to], b[rook] = b[rook], "."
        if n.castle:
            for sq, gone in ((60, "KQ"), (4, "kq"), (63, "K"), (56, "Q"), (7, "k"), (0, "q")):
                if a == sq or t == sq:
                    for g in gone:
                        n.castle = n.castle.replace(g, "")
        return n

    def legal(self):
        return [mv for mv in self.pseudo() if not self.after(mv).in_check(self.white)]

    def key(self):
        return "".join(self.b) + str(self.white) + self.castle + str(self.ep)


# ---------- the computer player: looks a few moves ahead, then follows captures until the board is quiet ----------

def _place(kind, sq):
    """A small bonus for good squares: middle for pieces, forward for pawns, corner for the king. (White's side.)"""
    r, c = divmod(sq, 8)
    mid = 7 - abs(2 * r - 7) // 2 - abs(2 * c - 7) // 2
    if kind == "P":
        return (6 - r) * 7 + (12 if 2 <= c <= 5 and r <= 4 else 0) + (60 if r == 1 else 0)
    if kind in "NB":
        return mid * 6 - (12 if r == 7 else 0)
    if kind == "K":
        return (18 if c in (1, 2, 6) else 0) - (7 - r) * 14
    return mid * (1 if kind == "Q" else 0) + (18 if kind == "R" and r == 1 else 0)


SCORE = {}
for _k, _v in VALUE.items():
    SCORE[_k] = [_v + _place(_k, s) for s in range(64)]
    SCORE[_k.lower()] = [-_v - _place(_k, s ^ 56) for s in range(64)]


def evaluate(p):
    s = sum(SCORE[x][i] for i, x in enumerate(p.b) if x != ".")
    return s if p.white else -s


class OutOfTime(Exception):
    pass


def _order(p, moves):
    b = p.b
    return sorted(moves, key=lambda m: -((10 * VALUE[b[m[1]].upper()] - VALUE[b[m[0]].upper()] // 10 + 1)
                                         if b[m[1]] != "." else 900 if m[2] == "Q" else 0))


def _search(p, depth, alpha, beta, stop, ply):
    if time.time() > stop:
        raise OutOfTime
    quiet = depth <= 0
    if quiet:
        stand = evaluate(p)
        if stand >= beta or ply > 14:
            return stand
        alpha = max(alpha, stand)
    any_legal = False
    for mv in _order(p, p.pseudo(captures=quiet)):
        n = p.after(mv)
        if n.in_check(p.white):
            continue
        any_legal = True
        v = -_search(n, depth - 1, -beta, -alpha, stop, ply + 1)
        if v >= beta:
            return v
        alpha = max(alpha, v)
    if not any_legal and not quiet:
        return -100000 + ply if p.in_check() else 0
    return alpha


def best_move(p, level, seen=()):
    """level 1 easy, 2 medium, 3 hard."""
    moves = _order(p, p.legal())
    random.shuffle(moves) if level == 1 else None
    seconds, deepest, noise = {1: (1.0, 1, 90), 2: (2.0, 2, 25), 3: (6.0, 9, 0)}[level]
    stop, best = time.time() + seconds, moves[0]
    try:
        for depth in range(1, deepest + 1):
            scored = []
            top = -10 ** 9
            for mv in moves:
                n = p.after(mv)
                v = -_search(n, depth - 1, -10 ** 9, -top + 200 if noise else -top, stop, 1)
                if n.key() in seen:
                    v -= 40                      # don't shuffle back and forth
                v += random.randint(0, noise) if noise else 0
                scored.append((v, mv))
                top = max(top, v)
            scored.sort(key=lambda x: -x[0])
            moves = [m for _, m in scored]
            best = moves[0]
    except OutOfTime:
        pass
    return best


# ---------- the game on the TV ----------

class Chess:
    """One table. seats: {"w": player id, "b": player id or "hub"}. The hub thinks in its own thread."""
    title = "Barnyard Chess"

    def __init__(self):
        self.lock = threading.RLock()
        self.seen, self.names = {}, {}
        self.clear()

    def clear(self):
        self.seats, self.level = {}, 2
        self.pos, self.last, self.over, self.past = Position(), "", "", []
        self.round = getattr(self, "round", 0) + 1

    def touch(self, pid, nm):
        self.seen[pid], self.names[pid] = time.time(), nm
        live = [p for p in self.seats.values() if p != "hub" and time.time() - self.seen.get(p, 0) < 120]
        if self.seats and not live:
            self.clear()

    def leave(self, pid):
        with self.lock:
            if pid in self.seats.values():
                if "hub" in self.seats.values() or len(self.seats) < 2 or self.over:
                    self.clear()
                else:
                    self.over = f"{self.names.get(pid, 'The other player')} left the game"
                    self.seats = {k: v for k, v in self.seats.items() if v != pid}

    def side(self, pid):
        return next((k for k, v in self.seats.items() if v == pid), "")

    def act(self, pid, choice, key):
        with self.lock:
            if key != self.key(pid):
                return
            me = self.side(pid)
            if choice in ("easy", "medium", "hard") and not self.seats:
                self.level = {"easy": 1, "medium": 2, "hard": 3}[choice]
                self.seats = {"w": pid, "b": "hub"}
            elif choice == "tv" and not self.seats:
                self.seats = {"w": pid}
            elif choice == "sit" and len(self.seats) == 1 and not me and not self.over:
                self.seats["b"] = pid
            elif choice == "again" and self.over:
                self.clear()
            elif me and not self.over and len(self.seats) == 2 and me == ("w" if self.pos.white else "b"):
                mv = next((m for m in self.pos.legal() if name(m[0]) + name(m[1]) == choice), None)
                if mv:
                    self.play(mv)           # a pawn reaching the end becomes a queen (first in the list)
                    if not self.over and self.seats.get("b") == "hub":
                        threading.Thread(target=self.think, args=(self.round, self.pos), daemon=True).start()

    def play(self, mv):
        self.past.append(self.pos.key())
        self.pos, self.last = self.pos.after(mv), name(mv[0]) + name(mv[1])
        if not self.pos.legal():
            if self.pos.in_check():
                self.over = "Checkmate! " + ("Black" if self.pos.white else "White") + " wins"
            else:
                self.over = "Stalemate, a draw"
        elif self.past.count(self.pos.key()) >= 2:
            self.over = "The same position three times, a draw"
        elif sum(x != "." for x in self.pos.b) == 2:
            self.over = "Only the kings are left, a draw"

    def think(self, round_, pos):
        mv = best_move(pos, self.level, self.past)
        with self.lock:
            if self.round == round_ and self.pos is pos:
                self.play(mv)

    def key(self, pid):
        """Changes whenever the choices on this player's screen do."""
        return f"{self.round}-{len(self.seats)}-{self.side(pid)}-{len(self.past)}-{bool(self.over)}"

    def view(self, pid):
        with self.lock:
            me, choices, moves = self.side(pid), [], []
            turn = "w" if self.pos.white else "b"
            if not self.seats and not self.over:
                status = "Who do you want to play?"
                choices = [("easy", "The hub, easy"), ("medium", "The hub, medium"), ("hard", "The hub, hard"),
                           ("tv", "Another TV or phone")]
            elif self.over:
                status = self.over
                choices = [("again", "New game")] if me or not self.seats else []
            elif len(self.seats) == 1:
                if me:
                    status = "Waiting for the other player. Open Games, then Barnyard Chess on another TV, or /play/ on the hub with a phone."
                else:
                    who = self.names.get(next(iter(self.seats.values())), "Someone")
                    status = f"{who} wants to play"
                    choices = [("sit", f"Play {who}")]
            elif not me:
                status = "You're watching. " + ("White" if self.pos.white else "Black") + " to move."
            elif me == turn:
                status = ("Check! " if self.pos.in_check() else "") + "Your move. You're " + \
                         ("white." if me == "w" else "black.")
                moves = sorted({name(a) + name(b) for a, b, _ in self.pos.legal()})
            else:
                other = self.seats["b" if me == "w" else "w"]
                status = "The hub is thinking..." if other == "hub" else f"{self.names.get(other, 'The other player')} is thinking..."
            return {"title": self.title, "status": status, "board": "".join(self.pos.b), "you": me or "w", "moves": moves,
                    "last": self.last, "key": self.key(pid),
                    "choices": [{"id": i, "label": l} for i, l in choices]}
