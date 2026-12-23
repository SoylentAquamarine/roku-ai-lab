"""Pecking Order, the trivia game: everyone answers the same question at the same time, on any TV or phone in the house.
Questions come from the Open Trivia Database (opentdb.com, CC BY-SA 4.0, free, no key); if it can't be reached,
a few built-in ones are used."""
import html, json, random, threading, time, urllib.request

TOPICS = [("any", "A bit of everything", None), ("general", "General knowledge", 9), ("film", "Movies", 11),
          ("music", "Music", 12), ("tv", "Television", 14), ("games", "Video games", 15), ("science", "Science and nature", 17),
          ("computers", "Computers", 18), ("history", "History", 23)]
QUESTIONS, ANSWER_TIME, REVEAL_TIME = 10, 25, 6
BUILT_IN = [
    ("Which planet is closest to the Sun?", "Mercury", ["Venus", "Mars", "Earth"]),
    ("How many bits are in a byte?", "8", ["4", "16", "10"]),
    ("What is the largest ocean on Earth?", "The Pacific", ["The Atlantic", "The Indian", "The Arctic"]),
    ("Which metal is liquid at room temperature?", "Mercury", ["Lead", "Tin", "Zinc"]),
    ("How many strings does a standard violin have?", "4", ["5", "6", "8"]),
    ("In which year did people first walk on the Moon?", "1969", ["1965", "1972", "1959"]),
    ("What gas do plants take in to make food?", "Carbon dioxide", ["Oxygen", "Nitrogen", "Helium"]),
    ("Which country gave the Statue of Liberty to the United States?", "France", ["Italy", "Spain", "Greece"]),
    ("What is the square root of 144?", "12", ["14", "11", "16"]),
    ("Which animal is the largest ever known to have lived?", "The blue whale", ["The African elephant", "The giant squid", "The mammoth"]),
]


def fetch(category):
    url = f"https://opentdb.com/api.php?amount={QUESTIONS}&type=multiple" + (f"&category={category}" if category else "")
    req = urllib.request.Request(url, headers={"User-Agent": "roku-ai-hub"})
    with urllib.request.urlopen(req, timeout=8) as r:
        d = json.load(r)
    if d.get("response_code") != 0:
        raise ValueError("no questions")
    return [(html.unescape(q["question"]), html.unescape(q["correct_answer"]),
             [html.unescape(x) for x in q["incorrect_answers"]]) for q in d["results"]]


class Trivia:
    title = "Pecking Order"

    def __init__(self):
        self.lock = threading.RLock()
        self.players = {}         # id -> {name, points, answer, when, seen, gain}
        self.serial = 0
        self.reset()

    def reset(self):
        self.phase, self.at, self.qs, self.until, self.source = "lobby", 0, [], 0, ""
        self.serial += 1
        for p in self.players.values():
            p.update(points=0, answer=None, gain=0)

    def touch(self, pid, name):
        now = time.time()
        for k in [k for k, p in self.players.items() if now - p["seen"] > 20 and k != pid]:
            del self.players[k]
        if pid not in self.players:
            if not self.players:
                self.reset()
            used = {p["name"] for p in self.players.values()}
            nick, n = name, 2
            while nick in used:
                nick, n = f"{name} {n}", n + 1
            self.players[pid] = {"name": nick, "points": 0, "answer": None, "when": 0, "gain": 0, "seen": now}
        self.players[pid]["seen"] = now
        self.advance(now)

    def leave(self, pid):
        with self.lock:
            self.players.pop(pid, None)

    def advance(self, now):
        if self.phase == "ask" and (now > self.until or all(p["answer"] is not None for p in self.players.values())):
            for p in self.players.values():
                p["gain"] = 0
                if p["answer"] is not None and self.options[p["answer"]] == self.qs[self.at][1]:
                    p["gain"] = 50 + max(0, round(50 * (self.until - p["when"]) / ANSWER_TIME))   # quick = more points
                    p["points"] += p["gain"]
            self.phase, self.until = "reveal", now + REVEAL_TIME
            self.serial += 1
        elif self.phase == "reveal" and now > self.until:
            self.at += 1
            if self.at >= len(self.qs):
                self.phase = "end"
                self.serial += 1
            else:
                self.ask(now)

    def ask(self, now):
        _q, right, wrong = self.qs[self.at]
        self.options = [right] + list(wrong)
        random.shuffle(self.options)
        for p in self.players.values():
            p.update(answer=None, gain=0)
        self.phase, self.until = "ask", now + ANSWER_TIME
        self.serial += 1

    def load(self, category, serial):
        try:
            qs, source = fetch(category), "Questions: opentdb.com"
        except Exception:
            qs, source = random.sample(BUILT_IN, len(BUILT_IN)), "Built-in questions (opentdb.com didn't answer)"
        with self.lock:
            if self.phase == "loading" and self.serial == serial:
                self.qs, self.source, self.at = qs, source, 0
                self.ask(time.time())

    def act(self, pid, choice, key):
        if key != self.key(pid):
            return
        me = self.players[pid]
        if self.phase == "lobby":
            topic = next((t for t in TOPICS if t[0] == choice), None)
            if topic:
                self.phase = "loading"
                self.serial += 1
                threading.Thread(target=self.load, args=(topic[2], self.serial), daemon=True).start()
        elif self.phase == "ask" and me["answer"] is None and choice in ("0", "1", "2", "3"):
            me["answer"], me["when"] = int(choice), time.time()
            self.advance(time.time())
        elif self.phase == "end" and choice == "again":
            self.reset()

    def key(self, pid):
        return f"{self.serial}-{self.phase}-{self.players[pid]['answer'] is not None}"

    def view(self, pid):
        me, now = self.players[pid], time.time()
        ranked = sorted(self.players.items(), key=lambda kv: -kv[1]["points"])
        scene, log, wait, choices, secs = "", "", "", [], 0
        status = f"Question {self.at + 1} of {len(self.qs)}" if self.qs else "Everyone in the house can join"
        if self.phase == "lobby":
            scene = ("Pick a topic to start.\n\nMore players: open Games, then Pecking Order on another Roku, "
                     "or open the hub's /play/ page on a phone.")
            choices = [(t[0], t[1]) for t in TOPICS][:6]
        elif self.phase == "loading":
            scene, wait = "Getting the questions...", "One moment"
        elif self.phase == "ask":
            scene, log, secs = self.qs[self.at][0], self.source, max(0, round(self.until - now))
            if me["answer"] is None:
                choices = [(str(i), o) for i, o in enumerate(self.options)]
            else:
                n = sum(p["answer"] is None for p in self.players.values())
                wait = f"You said: {self.options[me['answer']]}\nWaiting for {n} more"
        elif self.phase == "reveal":
            right = self.qs[self.at][1]
            scene = f"{self.qs[self.at][0]}\n\nAnswer: {right}"
            log = "\n".join(f"{p['name']}: +{p['gain']}" for _, p in ranked[:4])
            wait = f"Right! +{me['gain']}" if me["gain"] else ("Too slow" if me["answer"] is None else "Not this time")
        else:
            top = ranked[0][1]
            scene = f"{top['name']} wins with {top['points']} points!" if len(ranked) > 1 else f"You scored {me['points']} points."
            log = "\n".join(f"{i + 1}.  {p['name']}  {p['points']}" for i, (_, p) in enumerate(ranked[:4]))
            choices = [("again", "Play again")]
        return {"title": self.title, "status": status, "scene": scene, "log": log, "wait": wait, "seconds": secs,
                "key": self.key(pid), "choices": [{"id": i, "label": l} for i, l in choices], "foes": [],
                "players": [{"name": p["name"], "pic": "", "detail": str(p["points"]), "hp": 0, "max": 0, "you": k == pid,
                             "turn": self.phase == "ask" and p["answer"] is None} for k, p in ranked]}
