---
title: Games
---

# Barnyard games on a Roku

22 games you play with the ordinary TV remote, plus **[Barnyard Doom](doom.md)**. No game controller, no account, nothing
to install on the TV beyond the Roku AI Hub app. They share one barnyard, with a different animal in charge of each game.

![The Games page](images/games/games.jpg)

> **Status:** the games are new. Most were played on a Philips Roku TV (Roku OS 16.0.4). What was tested where is in the
> [findings log](findings.md). The code is on the [`games` branch](https://github.com/SoylentAquamarine/roku-ai-lab/tree/games)
> until it's merged.

## The same buttons everywhere

| Button | What it does |
|---|---|
| Arrows, OK | Play |
| Play | Pause |
| Instant Replay | Restart |
| Back | Leave |

The bottom of the screen always shows the goal of the game and what its buttons do. Nothing is saved: leaving a game ends it
(except Doom, which waits 15 minutes). When a game ends, an animal brings the news on the left and a sign on the right shows
the buttons, so you can still see how the board ended. In night mode everything is dimmer.

## Arcade games

### Coop Invaders
*Space Invaders style.* Shoot every hen before the flock reaches the ground.

![Coop Invaders](images/games/coop-invaders.jpg)

- **Buttons:** Left / Right drive the tractor, OK fires corn (hold it to keep firing)
- The flock starts at a crawl and speeds up as it shrinks; every wave is 12% faster than the last. The hens turn to face the way they walk. Hay barricades crumble under eggs and corn. A flying pig is worth 50 to 300 points, and floats off to heaven with a harp. An extra tractor at 1,500 points.

### Duck Parade
*Snake.* Eat the corn and grow the parade of ducklings. Don't hit the fence or your own ducklings.

![Duck Parade](images/games/duck-parade.jpg)

- **Buttons:** Arrows steer
- It gets faster with every ear of corn.

### Egg Crate
*Falling blocks.* Fill whole rows of the crate to clear them.

![Egg Crate](images/games/egg-crate.jpg)

- **Buttons:** Left / Right move, Up turns, Down drops faster, OK drops at once
- More rows at once are worth more: 100, 300, 500, 800, times the level.

### Barn Buster
*Brick breaker.* Knock out every board and keep the goat in the air.

![Barn Buster](images/games/barn-buster.jpg)

- **Buttons:** Left / Right move the straw bed, OK launches
- Where the goat lands on the bed decides which way it flies. Each level has another row.

### When Pigs Fly
*One-button flyer.* Fly through the gaps.

![When Pigs Fly](images/games/when-pigs-fly.jpg)

- **Buttons:** OK or Up flaps
- Every 10 posts is a level. Each level picks two or three kinds of tall farm things for the ground and two or three for the sky, and the first posts of a new level still mix in the old ones, so it changes gradually.

![The sixteen kinds of posts](images/games/when-pigs-fly-posts.jpg)

### Corn Maze
*3D maze.* You're a lost cow: find the red barn.

![Corn Maze](images/games/corn-maze.jpg)

- **Buttons:** Up / Down walk, Left / Right turn, OK shows the map
- Every maze is new, and the next one is bigger.

## Board games

### Cows and Pigs
*Four in a row.* Get four cows in a row before the TV gets four pigs.

![Cows and Pigs](images/games/cows-and-pigs.jpg)

- **Buttons:** Left / Right pick a column, OK drops a cow
- The TV plays the pigs.

### Black Sheep
*Reversi.* Trap black sheep between white ones to turn them white. Most sheep wins.

![Black Sheep](images/games/black-sheep.jpg)

- **Buttons:** Arrows move, OK places a sheep on a dotted square
- The dots show where you can go.

## Card games

### Crazy Goats
*Crazy eights, 1 to 4 players.* Match the suit or the number; first one out of cards wins. Eights are wild.

- **Buttons:** Left / Right pick, OK plays, Up draws
- Several TVs and phones can sit at one table; farm animals fill the empty chairs.

### Haystack Solitaire
*Klondike.* Build each suit from ace to king at the top right.

![Haystack Solitaire](images/games/haystack-solitaire.jpg)

- **Buttons:** OK picks up and puts down, OK twice sends a card where it fits, >> deals

### Barn Poker
*Video poker, jacks or better.* Keep your best cards and draw the rest.

![Barn Poker](images/games/barn-poker.jpg)

- **Buttons:** Arrows move, OK keeps a card or draws
- Played for eggs, which are worth nothing.

### Foxy 21
*Blackjack.* Get closer to 21 than the fox without going over.

![Foxy 21](images/games/foxy-21.jpg)

- **Buttons:** Left / Right choose, OK does it
- Also for eggs.

### High Hen, Low Hen
*Higher or lower.* Is the next card higher or lower? See how far you get.

![High Hen, Low Hen](images/games/high-hen-low-hen.jpg)

- **Buttons:** Up: higher, Down: lower
- Aces are low, ties count for you.

### Choose the deck
One choice, for every card game on every TV: **Classic**, **Barnyard**, **Big Print** (easy to read from the couch) or
**Four Colour** (a colour for every suit). Kept on the hub in `state/deck`.

![The four decks](images/games/decks.jpg)

## Puzzle games

### 2048 Eggs
*2048.* Join equal eggs until you make a 2048 egg.

![2048 Eggs](images/games/2048-eggs.jpg)

- **Buttons:** Arrows roll every egg that way

### Skunk Patrol
*Minesweeper.* Dig up every square without waking a skunk.

![Skunk Patrol](images/games/skunk-patrol.jpg)

- **Buttons:** OK digs, \* or >> plants a flag, OK on a number clears around it when its flags are set
- The first dig is always safe.

### Horse Power
*Sokoban.* Push every hay bale onto a green spot.

![Horse Power](images/games/horse-power.jpg)

- **Buttons:** Arrows walk and push, OK undoes
- Every puzzle is new, and made backwards from its solution, so it can always be solved.

### Bedtime in the Barn
*Lights out.* Turn every window dark. Each switch also flips the windows beside it.

![Bedtime in the Barn](images/games/bedtime-in-the-barn.jpg)

- **Buttons:** Arrows move, OK switches

### Barn Pairs
*Memory.* Find all twelve pairs.

![Barn Pairs](images/games/barn-pairs.jpg)

- **Buttons:** Arrows move, OK turns a card over

### Farmer Says
*Repeat the lights.* Watch the animals light up, and listen: each has its own voice. Then repeat the order.

![Farmer Says](images/games/farmer-says.jpg)

- **Buttons:** The arrow for each animal
- One more every round.

### Wise Owl Words
*Word guessing.* Guess the five-letter word in six tries. Green: right place. Yellow: wrong place.

![Wise Owl Words](images/games/wise-owl-words.jpg)

- **Buttons:** Arrows pick a letter, OK types it, << deletes

## Play Together

### Cluck and Dagger
*Turn-based adventure.* Clear nine rooms together and beat the boss in the last one.

![Cluck and Dagger](images/games/cluck-and-dagger.jpg)

- **Buttons:** Arrows pick, OK chooses
- Every Roku and phone in the house can join the same party. The rules and dice are plain Python on the hub; if Ollama runs there too, it adds a description of each room.

### Pecking Order
*Trivia.* Ten questions. Everyone answers at the same time, and quick answers score more.

![Pecking Order](images/games/pecking-order.jpg)

- **Buttons:** Arrows pick, OK answers

### Several players
Cluck and Dagger, Pecking Order and Crazy Goats first ask: **Play now**, **Create a lobby**, or **Join** one that's open.
In a lobby everybody sees who's there, and the one who made it starts the game. While a lobby is open, every TV's home
screen shows a tile to join it (within half a minute). Phones join at `http://HUB:8090/play/`. Several tables can run at
the same time. If the maker leaves, the next player becomes the host.

## Barnyard Doom

The real Doom engine, with free levels and our own barnyard pictures and voices: **[its own page](doom.md)**.

[![Barnyard Doom](images/games/doom-farmer.jpg)](doom.html)

## Sound

Every game has sound effects: moos, clucks, quacks, pops and chimes. All of them are computed by `tools/make_sounds.py`
(an animal's voice is a buzz with overtones, shaped like a throat shapes it); there are no recordings. The hub serves them
as WAV files at `/sounds/`, and the app fetches a game's sounds when it opens. A Roku plays up to four at a time. Use the TV's
volume buttons to turn them down.

## How they work

- **On the Roku:** 19 games run in the TV app (`channels/roku-ai-ui/components/games/`), so there's no delay.
- **On the hub:** Cluck and Dagger, Pecking Order and Crazy Goats run in `hub/game_*.py`. TVs ask for the current
  view about once a second (`POST /api/games/<game>/<cmd>`), so several can play together.
- **The storyteller:** config `"games": {"story_model": "qwen2.5:3b"}` picks the Ollama model for the adventure; `""` turns it off.
- **Pictures** are drawn by `tools/make_game_images.py`, the decks by `tools/make_cards.py`. The hub serves the decks at `/cards/<deck>/`.

### Add a game of your own

1. Write it in a file in `channels/roku-ai-ui/components/games/`: an object with `start`, `key` and `tick`. `GameHost.brs`
   explains the fields it can set: `speed` (seconds between ticks), `scoreText`, `over` and `overText`, `won`, `nextLevel`.
2. Make a sound with `m.noise.Push("pop")`. List the sounds in `gameSounds()` so they're fetched early.
3. Add it to `gameCreate()`, `gameHelp()` (goal and buttons) and `kinds` in `GameHost.brs`.
4. Give it a tile: `G` and `SECTIONS` in `hub/update_status.py`.
5. Run the hub installer again (or `hub/build_lib.py`), then close and reopen the app on the TV. No sideloading.

Two things that work in simulators but not on a real Roku: comparing a node's colour with a text (it comes back as a number),
and expecting a new sound to play at once (it has to download first).

Chess (`game:chess`) works but isn't on the menus.

## Credits

- **Classic deck:** Byron Knoll's vector playing cards, public domain, from
  [notpeter/Vector-Playing-Cards](https://github.com/notpeter/Vector-Playing-Cards) (commit `861b338`). The back is ours.
- **Monsters and rooms in the adventure:** tiles from Dungeon Crawl Stone Soup, CC0, from
  [crawl/tiles](https://github.com/crawl/tiles) (commit `a6ea165`), made bigger by `tools/make_rpg_images.py`. Tiles on
  that project's unknown-licence list aren't used.
- **Trivia questions:** [Open Trivia Database](https://opentdb.com/), CC BY-SA 4.0, with a few built in for when it can't be reached.
- Letters and chess pieces are drawn with the free DejaVu fonts.
- **Doom:** see [its page](doom.md#credits).
