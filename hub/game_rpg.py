"""Cluck and Dagger: a turn-based adventure shared by every TV and phone in the house.

The rules, dice, monsters and rooms are plain Python here, so the game is always fair and never waits. The hub's local
AI (Ollama) is only the storyteller: it describes rooms and big moments a few seconds later, when it's ready. With no
AI running, short built-in descriptions are used. Settings: config "games": {"story_model": "qwen2.5:3b"} ("" = no AI).
One party, in memory only. The adventure ends when nobody has been playing for a while.
"""
import json, os, queue, random, threading, time, urllib.request

ROOMS = 9                 # the last one is the boss
AWAY = 15                 # seconds without a sign of life: the player's turns are skipped
SLOW = 90                 # seconds to choose before the player just defends
GONE = 600                # nobody around this long: the adventure is over

CLASSES = {
    "warrior": {"label": "Cow Knight", "pic": "farm-11", "hp": 34, "hit": (1, 8, 3), "power": "Stampede", "about": "hits every enemy"},
    "rogue": {"label": "Sly Duck", "pic": "farm-10", "hp": 26, "hit": (1, 6, 4), "power": "Pounce", "about": "does triple damage"},
    "mage": {"label": "Goat Wizard", "pic": "farm-9", "hp": 22, "hit": (1, 6, 2), "power": "Exploding turnip", "about": "splats every enemy"},
    "healer": {"label": "Mother Hen", "pic": "farm-0", "hp": 28, "hit": (1, 6, 2), "power": "Warm nest", "about": "heals the whole party"},
}
THEMES = {
    "fox": {
        "label": "The Fox's Den", "style": "a heroic farmyard fairy tale with silly jokes",
        "rooms": ["a hen house with every light out", "a barn stacked with creaking hay", "a corn field that rustles back",
                  "the farmer's kitchen, terrifying at eye level", "a duck pond wrapped in fog", "a scarecrow's lonely hill",
                  "a tractor shed smelling of oil", "a root cellar full of pumpkins", "a hollow log lined with feathers",
                  "a windmill that turns without wind"],
        "foes": [("Barn rat", 7, 3, "foe-rat"), ("Rude rooster", 11, 4, "hen-3"), ("Killer bee", 10, 5, "foe-bee"), ("Wolf", 14, 6, "foe-wolf"),
                 ("Angry yak", 20, 6, "foe-yak")],
        "boss": ("The Fox King", 46, 8, "farm-3")},
    "dungeon": {
        "label": "The Sunken Crypt", "style": "classic dungeon fantasy",
        "rooms": ["a flooded hall of cracked pillars", "a library where the books whisper", "a bridge over a glowing chasm",
                  "a forge that is still warm", "a chamber of mirrors", "a garden of pale mushrooms", "a guard room full of old bones",
                  "a chapel lit by blue candles", "a spiral stair slick with moss", "a wine cellar with one missing barrel"],
        "foes": [("Crypt bat", 7, 3, "foe-bat"), ("Skeleton", 11, 4, "foe-skeleton"), ("Ghoul", 14, 5, "foe-ghoul"), ("Iron imp", 10, 6, "foe-imp"),
                 ("Bog troll", 20, 6, "foe-troll")],
        "boss": ("The Drowned King", 46, 8, "foe-lich")},
    "space": {
        "label": "Derelict Station Nine", "style": "tense, funny science fiction on an abandoned space station",
        "rooms": ["a cargo bay with drifting crates", "a hydroponics deck gone wild", "a med bay with one flickering light",
                  "a corridor missing its gravity", "a mess hall set for a dinner nobody ate", "a reactor catwalk",
                  "a crew quarters covered in warnings", "an observation dome full of stars", "a server room that hums a tune",
                  "an airlock with a dent on the inside"],
        "foes": [("Repair drone", 8, 3, "foe-orb"), ("Slime crewman", 11, 4, "foe-blob"), ("Security bot", 13, 5, "foe-golem"), ("Void leech", 10, 6, "foe-leech"),
                 ("Rogue exosuit", 20, 6, "foe-iron")],
        "boss": ("The Station Mind", 46, 8, "foe-crystal")},
    "manor": {
        "label": "Blackthorn Manor", "style": "spooky haunted house with dry humour",
        "rooms": ["a ballroom where the music won't stop", "a nursery with a rocking horse in motion", "a kitchen with knives in rows",
                  "a greenhouse of black roses", "a study with a portrait that blinks", "an attic of covered furniture",
                  "a hallway longer than the house", "a bathroom with a full, cold tub", "a trophy room with one empty plaque",
                  "a cellar with fresh footprints"],
        "foes": [("Flying skull", 7, 3, "foe-skull"), ("Restless butler", 11, 4, "foe-ghost"), ("Ghost moth", 12, 5, "foe-moth"), ("Weeping maid", 10, 6, "foe-maid"),
                 ("Suit of armor", 20, 6, "foe-armor")],
        "boss": ("Lady Blackthorn", 46, 8, "foe-vampire")},
    "network": {
        "label": "Inside the Network", "style": "a comic quest inside a home computer network, with packets, routers and firewalls as places",
        "rooms": ["the Router Gate, where packets queue for miles", "a cavern of tangled cables", "the Cache, piled with old cookies",
                  "a firewall that is really on fire", "the Printer's lair, smelling of toner", "a cloud that is just fog",
                  "the Recycle Bin, deeper than it looks", "a port with ships numbered up to 65535", "the Buffer, where everything waits",
                  "a DNS office with a very long ledger"],
        "foes": [("Pop-up", 7, 3, "foe-wisp"), ("Bug", 11, 4, "foe-bug"), ("Worm", 10, 5, "foe-worm"), ("Spam golem", 14, 6, "foe-spam"),
                 ("Zip bomb", 20, 6, "foe-bomb")],
        "boss": ("The Blue Screen", 46, 8, "foe-blue")},
}


def roll(n, sides, plus=0):
    return sum(random.randint(1, sides) for _ in range(n)) + plus


class Storyteller:
    """Writes with the local AI in the background. Only the newest request matters; older ones are dropped."""

    def __init__(self):
        self.q = queue.Queue()
        self.model, self.url = "qwen2.5:3b", "http://127.0.0.1:11434"
        try:
            base = os.environ.get("HUB_BASE", "/srv/roku-ai-hub")
            cfg = json.load(open(os.path.join(base, "config.json"), encoding="utf-8"))
            self.model = cfg.get("games", {}).get("story_model", self.model)
            self.url = cfg.get("games", {}).get("story_url", self.url)
        except (OSError, ValueError):
            pass
        threading.Thread(target=self.loop, daemon=True).start()

    def tell(self, prompt, done):
        if self.model:
            self.q.put((prompt, done))

    def loop(self):
        while True:
            prompt, done = self.q.get()
            while not self.q.empty():
                prompt, done = self.q.get()
            try:
                body = {"model": self.model, "prompt": prompt, "stream": False, "keep_alive": "10m",
                        "options": {"num_predict": 65, "temperature": 0.9, "stop": ["\n\n"]}}
                req = urllib.request.Request(self.url + "/api/generate", data=json.dumps(body).encode(),
                                             headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    text = " ".join(json.load(r).get("response", "").split()).strip('"')
                cut = max(text.rfind("."), text.rfind("!"), text.rfind("?"))
                if cut > 30:
                    done(text[:cut + 1][:320])
            except Exception:
                pass


class Adventure:
    title = "Cluck and Dagger"

    def __init__(self):
        self.lock = threading.RLock()
        self.ai = Storyteller()
        self.serial = 0
        self.players = {}         # id -> hero, in turn order
        self.reset()

    def reset(self):
        self.phase = "theme"      # theme, explore, fight, won, lost
        self.theme = None
        self.room, self.turn, self.doors, self.foes = 0, None, [], []
        self.scene, self.log = "", []
        self.potions, self.gold, self.bonus = 2, 0, 0
        self.acted, self.since = set(), time.time()
        for p in self.players.values():
            p.update(cls=None, hp=0, max=0, charges=0, guard=False)
        self.serial += 1

    # ---------- people ----------
    def touch(self, pid, name):
        now = time.time()
        if self.players and all(now - p["seen"] > GONE for p in self.players.values()):
            self.players.clear()
            self.reset()
        if pid not in self.players:
            used, nick, n = {p["name"] for p in self.players.values()}, name, 2
            while nick in used:
                nick, n = f"{name} {n}", n + 1
            self.players[pid] = {"name": nick, "cls": None, "hp": 0, "max": 0, "charges": 0, "guard": False, "seen": now}
            self.serial += 1
        p = self.players[pid]
        if now - p["seen"] > AWAY:
            self.serial += 1
        p["seen"] = now
        self.watch_clock(now)

    def leave(self, pid):
        with self.lock:
            if pid not in self.players:
                return
            if self.phase == "theme" or not self.players[pid]["cls"]:
                del self.players[pid]
            else:
                self.players[pid]["seen"] = 0         # may come back with the same hero
            if not any(self.here(p) for p in self.players):
                self.players.clear()                  # the last one out ends the adventure
                self.reset()
            elif self.turn == pid:
                self.pass_turn()
            self.serial += 1

    def here(self, pid):
        return time.time() - self.players[pid]["seen"] < AWAY

    def heroes(self, up=True):
        """Heroes in the party who are here (and standing)."""
        return [k for k, p in self.players.items() if p["cls"] and self.here(k) and (p["hp"] > 0 or not up)]

    def name(self, pid):
        return self.players[pid]["name"]

    # ---------- telling the story ----------
    def note(self, text):
        self.log = (self.log + [text])[-4:]

    def tell(self, facts, keep):
        """Ask the AI to describe this. The text goes in "scene", after "keep", if the party hasn't moved on."""
        self.scene = keep
        mark = (self.phase, self.room, self.theme, self.round)
        party = ", ".join(f"{p['name']} the {CLASSES[p['cls']]['label'].lower()}" for p in self.players.values() if p["cls"])
        prompt = (f"You are the narrator of a game. Style: {THEMES[self.theme]['style']}. The heroes are brave barnyard animals: {party}. {facts} "
                  "Describe this moment to the players in at most two short, vivid sentences. Don't offer choices, "
                  "don't invent new enemies and don't say what the heroes do next.")

        def done(text):
            with self.lock:
                if (self.phase, self.room, self.theme, self.round) == mark:
                    self.scene = keep + "\n\n" + text
        self.ai.tell(prompt, done)

    # ---------- turns ----------
    round = 0

    def pass_turn(self):
        """Next standing hero who hasn't acted; when all have, the enemies strike and a new round starts."""
        self.since = time.time()
        self.serial += 1
        up = self.heroes()
        if self.phase == "fight":
            left = [k for k in up if k not in self.acted]
            if left:
                self.turn = left[0]
                return
            self.enemy_turn()
            if self.phase != "fight":
                return
            self.acted = set()
            up = self.heroes()
            self.turn = up[0] if up else None
        else:
            if not up:
                self.turn = None
            elif self.turn in up:
                self.turn = up[(up.index(self.turn) + 1) % len(up)]
            else:
                self.turn = up[0]

    def watch_clock(self, now):
        if self.phase not in ("explore", "fight"):
            return
        if self.turn is None or self.turn not in self.players or not self.players[self.turn]["cls"]:
            if self.heroes():
                self.pass_turn()
            return
        if not self.here(self.turn) or now - self.since > SLOW:
            who = self.turn
            if self.phase == "fight":
                self.players[who]["guard"] = True
                self.acted.add(who)
            if len(self.heroes()) > 1 or self.phase == "fight":
                if self.heroes():
                    self.note(f"{self.name(who)} hesitates.")
                    self.pass_turn()
            self.since = now

    # ---------- rooms ----------
    def new_doors(self):
        kinds = ["fight", "fight", "treasure", "shrine", "trap", "merchant"]
        looks = {"fight": ["The door with claw marks", "Toward the growling", "The dark passage"],
                 "treasure": ["The door with a golden glint", "The sealed door"],
                 "shrine": ["Follow the soft light", "The quiet door"],
                 "trap": ["The narrow shortcut", "The suspiciously clean door"],
                 "merchant": ["Toward the smell of soup", "The door with a bell on it"]}
        if self.room + 1 >= ROOMS:
            self.doors = [{"kind": "boss", "label": "The great door. Something waits behind it"}]
            return
        self.doors = [{"kind": k, "label": random.choice(looks[k])} for k in random.sample(sorted(set(kinds)), 2)]
        if not any(d["kind"] == "fight" for d in self.doors) and random.random() < 0.6:
            self.doors[0] = {"kind": "fight", "label": random.choice(looks["fight"])}
        random.shuffle(self.doors)

    def enter(self, kind):
        t = THEMES[self.theme]
        self.room += 1
        self.round += 1
        place = self.places[self.room % len(self.places)]
        up, foes = self.heroes(), []
        if kind == "boss":
            n, hp, dmg, pic = t["boss"]
            size = max(1, len(up))
            foes = [{"name": n, "hp": 0, "max": round(hp * (0.1 + 0.9 * size)), "dmg": dmg + 2 * (size - 1), "boss": True, "pic": pic}]
        elif kind == "fight":
            for _ in range(min(3, max(1, len(up) + random.choice([-1, 0, 0, 1])))):
                n, hp, dmg, pic = t["foes"][min(len(t["foes"]) - 1, random.randint(0, 1 + self.room // 2))]
                extra = max(0, len(up) - 1)          # a bigger party meets tougher enemies
                foes.append({"name": n, "hp": 0, "max": round((hp + self.room) * (1 + 0.15 * extra)), "dmg": dmg + self.room // 4 + 2 * extra, "pic": pic})
        if foes:
            names = {}
            for f in foes:
                f["hp"] = f["max"]
                names[f["name"]] = names.get(f["name"], 0) + 1
                if names[f["name"]] > 1:
                    f["name"] += f" {names[f['name']]}"
            self.phase, self.foes, self.acted = "fight", foes, set()
            who = " and ".join(f["name"] for f in foes)
            self.log = []
            self.note("Roll for it! The fight begins.")
            self.tell(f"They enter {place} and {who} attack{'s' if len(foes) == 1 else ''}.", f"You enter {place}. {who} block{'s' if len(foes) == 1 else ''} the way!")
            self.turn = up[0] if up else None
            self.since = time.time()
            self.serial += 1
            return
        self.phase = "explore"
        if kind == "treasure":
            g = roll(2, 10, 5)
            self.gold += g
            extra = ""
            if random.random() < 0.5:
                self.potions += 1
                extra = " and a potion"
            elif random.random() < 0.5:
                self.bonus += 1
                extra = " and a better blade: everyone hits 1 harder"
            self.note(f"You find {g} gold{extra}.")
            fact, line = "They find a hidden treasure.", f"You enter {place}. Something shines in the corner."
        elif kind == "shrine":
            for k in self.heroes(up=False):
                p = self.players[k]
                p["hp"] = min(p["max"], p["hp"] + p["max"] // 2)
                p["charges"] = 3
            self.note("The party rests: health and powers come back.")
            fact, line = "It is a safe, healing place and they rest.", f"You enter {place}. For once, nothing wants to eat you."
        elif kind == "trap":
            who = random.choice(up)
            d = roll(1, 20)
            if d >= 11:
                g = roll(1, 12, 6)
                self.gold += g
                self.note(f"A trap! {self.name(who)} rolls {d} and dodges, and finds {g} gold.")
                fact = f"{self.name(who)} spots a trap just in time."
            else:
                h = roll(1, 6, 1 + self.room // 3)
                self.players[who]["hp"] = max(1, self.players[who]["hp"] - h)
                self.note(f"A trap! {self.name(who)} rolls {d} and takes {h} damage.")
                fact = f"{self.name(who)} sets off a trap and is hurt."
            line = f"You enter {place}. Click."
        else:
            self.phase = "shop"
            self.note(f"You have {self.gold} gold.")
            fact, line = "A strange travelling merchant offers them goods.", f"You enter {place}. A merchant waves you over."
        if self.phase == "explore":
            self.new_doors()
        self.tell(f"They enter {place}. {fact}", line)
        self.pass_turn()

    # ---------- fighting ----------
    def hurt(self, foe, n):
        foe["hp"] -= n
        return " It falls!" if foe["hp"] <= 0 else ""

    def fight_action(self, pid, choice):
        p, c = self.players[pid], CLASSES[self.players[pid]["cls"]]
        me, foes = p["name"], self.foes
        n, sides, plus = c["hit"]
        plus += self.bonus
        p["guard"] = False
        if choice.startswith("hit"):
            i = int(choice[3:]) if choice[3:].isdigit() else 0
            f = foes[min(i, len(foes) - 1)]
            d = roll(1, 20)
            if d == 20:
                dmg = 2 * roll(n, sides, plus)
                self.note(f"{me} rolls a 20! {dmg} damage to {f['name']}.{self.hurt(f, dmg)}")
            elif d <= 3:
                self.note(f"{me} rolls {d} and misses {f['name']}.")
            else:
                dmg = roll(n, sides, plus)
                self.note(f"{me} hits {f['name']} for {dmg}.{self.hurt(f, dmg)}")
        elif choice == "power" and p["charges"] > 0:
            p["charges"] -= 1
            if p["cls"] == "healer":
                for k in self.heroes(up=False):
                    q = self.players[k]
                    q["hp"] = min(q["max"], q["hp"] + roll(2, 6, 4))
                self.note(f"{me} tucks everyone into a warm nest.")
            elif p["cls"] == "rogue":
                f = max(foes, key=lambda x: x["hp"])
                dmg = 3 * roll(n, sides, plus)
                self.note(f"{me} strikes from the shadows: {dmg} to {f['name']}.{self.hurt(f, dmg)}")
            else:
                dmg = roll(2, 6, 3 + self.bonus) if p["cls"] == "mage" else roll(1, 8, 3 + self.bonus)
                fell = sum(1 for f in foes if self.hurt(f, dmg))
                self.note(f"{me}: {c['power']}! {dmg} damage to every enemy." + (f" {fell} fall!" if fell else ""))
        elif choice == "potion" and self.potions > 0:
            self.potions -= 1
            low = min(self.heroes(up=False), key=lambda k: self.players[k]["hp"] / self.players[k]["max"])
            q = self.players[low]
            h = roll(2, 6, 6)
            q["hp"] = min(q["max"], q["hp"] + h)
            self.note(f"{me} gives a potion to {'themselves' if low == pid else q['name']}: +{h} health.")
        elif choice == "wild":
            d = roll(1, 20)
            stunt = random.choice(["swings from the ceiling", "throws a chair", "tries to befriend the enemy", "does a dramatic somersault",
                                   "sings, loudly and badly", "bluffs with total confidence", "kicks over everything in reach"])
            if d >= 13:
                dmg = roll(3, 6, 2)
                fell = sum(1 for f in foes if self.hurt(f, dmg))
                self.note(f"{me} {stunt}, rolls {d}... it works! {dmg} to every enemy." + (f" {fell} fall!" if fell else ""))
            elif d <= 5:
                h = roll(1, 6)
                p["hp"] = max(1, p["hp"] - h)
                self.note(f"{me} {stunt}, rolls {d}... ouch. {h} damage to {me}.")
            else:
                self.note(f"{me} {stunt}, rolls {d}. Everyone pretends not to have seen it.")
        elif choice == "guard":
            p["guard"] = True
            self.note(f"{me} braces for the next blow.")
        else:
            return
        self.acted.add(pid)
        self.foes = [f for f in foes if f["hp"] > 0]
        if not self.foes:
            self.win_fight(any(f.get("boss") for f in foes))
        else:
            self.pass_turn()

    def enemy_turn(self):
        for f in self.foes:
            up = self.heroes()
            if not up:
                break
            k = random.choice(up)
            p, d = self.players[k], roll(1, 20)
            if f.get("boss") and random.random() < 0.3:
                h = max(1, f["dmg"] // 2 + roll(1, 4))
                for j in up:
                    q = self.players[j]
                    q["hp"] = max(0, q["hp"] - (h // 2 if q["guard"] else h))
                self.note(f"{f['name']} shakes the room: {h} damage to everyone!")
            elif d <= 6:
                self.note(f"{f['name']} misses {p['name']}.")
            else:
                h = roll(1, f["dmg"], 1)
                if p["guard"]:
                    h = max(1, h // 2)
                p["hp"] = max(0, p["hp"] - h)
                self.note(f"{f['name']} hits {p['name']} for {h}." + (f" {p['name']} is down!" if p["hp"] == 0 else ""))
        for p in self.players.values():
            p["guard"] = False
        if not self.heroes():
            if any(self.players[k]["cls"] for k in self.players if self.here(k)):
                self.phase, self.turn = "lost", None
                self.serial += 1
                self.round += 1
                foe = self.foes[0]["name"]
                self.tell(f"The whole party is defeated by {foe} in room {self.room} of {ROOMS}. This is a sad but funny ending.",
                          f"The party falls to {foe}, {self.room} rooms in.")

    def win_fight(self, boss):
        g = roll(2, 6, 2 + self.room)
        self.gold += g
        for p in self.players.values():
            if p["cls"] and p["hp"] <= 0:
                p["hp"] = p["max"] // 3
        self.round += 1
        if boss:
            self.phase, self.turn = "won", None
            self.serial += 1
            self.tell(f"The heroes defeat {THEMES[self.theme]['boss'][0]} and win the whole adventure with {self.gold} gold.",
                      f"{THEMES[self.theme]['boss'][0]} is beaten! You leave with {self.gold} gold and a story nobody will believe.")
            return
        self.phase = "explore"
        self.note(f"Victory! {g} gold.")
        self.new_doors()
        self.scene = "The room is quiet again. Two ways lead on." if len(self.doors) > 1 else "The room is quiet. Only one door is left."
        self.pass_turn()

    # ---------- what the players press ----------
    def act(self, pid, choice, key):
        if key != self.key(pid) or choice not in [c[0] for c in self.choices(pid)]:
            return
        p = self.players[pid]
        if self.phase == "theme":
            self.theme, self.phase = choice, "explore"
            self.places = THEMES[choice]["rooms"][:]
            random.shuffle(self.places)
            self.scene = f"{THEMES[choice]['label']}. {ROOMS} rooms lie ahead, and something large in the last one."
            self.new_doors()
            self.serial += 1
        elif self.phase in ("won", "lost"):
            self.reset()
        elif not p["cls"]:
            c = CLASSES[choice]
            p.update(cls=choice, max=c["hp"], hp=c["hp"], charges=3)
            self.note(f"{p['name']} joins as a {c['label'].lower()}.")
            if self.turn is None:
                self.turn, self.since = pid, time.time()
            self.serial += 1
        elif self.phase == "explore":
            self.enter(self.doors[int(choice[4:])]["kind"])
        elif self.phase == "shop":
            if choice == "buy-potion":
                self.gold -= 12
                self.potions += 1
                self.note(f"One potion, 12 gold. {self.gold} gold left.")
                self.serial += 1
            elif choice == "buy-blade":
                self.gold -= 25
                self.bonus += 1
                self.note(f"Sharper weapons: everyone hits 1 harder. {self.gold} gold left.")
                self.serial += 1
            else:
                self.phase = "explore"
                self.new_doors()
                self.pass_turn()
        elif self.phase == "fight":
            self.fight_action(pid, choice)

    def choices(self, pid):
        p = self.players[pid]
        if self.phase == "theme":
            return [(k, t["label"]) for k, t in THEMES.items()]
        if self.phase in ("won", "lost"):
            return [("again", "A new adventure")]
        if not p["cls"]:
            return [(k, f"{c['label']}: {c['power']} {c['about']}") for k, c in CLASSES.items()]
        if self.turn != pid or p["hp"] <= 0:
            return []
        if self.phase == "explore":
            return [(f"door{i}", d["label"]) for i, d in enumerate(self.doors)]
        if self.phase == "shop":
            out = []
            if self.gold >= 12:
                out.append(("buy-potion", "Buy a potion (12 gold)"))
            if self.gold >= 25:
                out.append(("buy-blade", "Sharpen every weapon (25 gold)"))
            return out + [("go", "Move on")]
        c = CLASSES[p["cls"]]
        out = [(f"hit{i}", f"Attack {f['name']}") for i, f in enumerate(self.foes)]
        if p["charges"] > 0:
            out.append(("power", f"{c['power']}: {c['about']} ({p['charges']} left)"))
        if self.potions > 0:
            out.append(("potion", f"Potion for the weakest hero ({self.potions} left)"))
        out.append(("wild", "Do something crazy (roll a 20-sided die)"))
        if len(out) < 6:
            out.append(("guard", "Brace: take half damage"))
        return out[:6]

    def key(self, pid):
        """Changes when this player's choices do, not when somebody else moves."""
        if self.phase in ("explore", "fight", "shop") and self.turn != pid:
            return "wait" if self.players[pid]["cls"] else f"who-{self.theme}"
        return f"{self.serial}-{self.phase}"

    def view(self, pid):
        me, wait, scene = self.players[pid], "", self.scene
        choices = self.choices(pid)
        if self.phase == "theme":
            status = "Choose an adventure"
            scene = "Where will the adventure take you? The first choice counts."
        elif self.phase in ("won", "lost"):
            status = "Victory!" if self.phase == "won" else "Game over"
        else:
            status = f"{THEMES[self.theme]['label']}   ·   Room {self.room} of {ROOMS}   ·   {self.gold} gold"
            if not me["cls"]:
                status = "Who are you?"
            elif not choices:
                if self.turn and self.turn != pid:
                    wait = f"{self.name(self.turn)} is choosing..."
                elif me["hp"] <= 0:
                    wait = "You're down. Your friends can still save you!"
            else:
                status += "   ·   Your turn"
        people = []
        for k, p in self.players.items():
            c = CLASSES.get(p["cls"])
            people.append({"name": p["name"], "pic": c["pic"] if c else "", "you": k == pid, "turn": k == self.turn, "hp": p["hp"], "max": p["max"],
                           "detail": "away" if not self.here(k) else "choosing" if not c else
                           f"{c['label']} {p['hp']}/{p['max']}" if p["hp"] > 0 else "down"})
        return {"title": self.title, "status": status, "room": "room-" + self.theme if self.theme else "", "scene": scene, "log": "\n".join(self.log), "wait": wait, "seconds": 0,
                "key": self.key(pid), "choices": [{"id": i, "label": l} for i, l in choices], "players": people,
                "foes": [{"name": f["name"], "detail": f"{f['hp']}/{f['max']}", "pic": f["pic"], "boss": bool(f.get("boss")), "hp": f["hp"], "max": f["max"], "you": False, "turn": False}
                         for f in self.foes] if self.phase == "fight" else []}
