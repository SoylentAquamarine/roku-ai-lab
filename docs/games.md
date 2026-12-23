---
title: Games
---

# Games

The **Games** button (`menu:games`) opens five sections: Arcade, Board, Card and Puzzle Games, and Play Together (the games several TVs can join). Nothing is saved: leaving a game ends it.

The same keys work everywhere: arrows and OK play, **Play** pauses, **Instant Replay** restarts, **Back** leaves.

| Game | What it is |
|---|---|
| Coop Invaders | Chickens drop eggs, your tractor fires corn |
| Cluck and Dagger | A turn-based adventure; every Roku and phone in the house can join the same party |
| Pecking Order | Trivia; everyone answers at the same time |
| Duck Parade | Snake with ducklings |
| 2048 Eggs | 2048 |
| Egg Crate | Falling blocks |
| Barn Buster | Brick breaker with a goat |
| When Pigs Fly | One button |
| Corn Maze | A 3D maze; OK shows the map |
| Farmer Says | Repeat the animals |
| Barn Pairs | Memory |
| Skunk Patrol | Minesweeper; \* or >> puts a flag |
| Horse Power | Push the hay onto the spots; every puzzle is new and can be solved |
| Bedtime in the Barn | Lights out |
| Wise Owl Words | Guess the five-letter word |
| Cows and Pigs | Four in a row |
| Black Sheep | Reversi |
| **Cards:** Crazy Goats | Crazy eights for up to four TVs and phones; farm animals fill empty chairs |
| Haystack Solitaire | Klondike |
| Barn Poker | Video poker, jacks or better |
| Foxy 21 | Blackjack for eggs |
| High Hen, Low Hen | Higher or lower |

**Choose the deck** (in Cards) sets one deck for every card game on every TV: Classic, Barnyard, Big Print or Four
Colour. The choice is kept on the hub in `state/deck`.

A finished game never covers the board: an animal brings the news on the left, a sign on the right shows the buttons.
Chess (`game:chess`) works but isn't on the menus.

## Doom

A tile of its own on the home screen (button id `doom:`). The real Doom engine runs on the hub, one copy per TV, and the TV shows its pictures; the remote's keys travel with each request for the next picture. Installed with `bash hub/doom/build.sh <HUB_BASE>/doom`, which downloads and compiles the engine, fetches the free Freedoom levels, and draws the barnyard art. No sound.

Arrows walk and turn, OK shoots, rewind / fast forward sidestep, * changes weapon, Back leaves. Doors open by walking into them. Leaving pauses the game; it's kept for 15 minutes.

- `hub/doom/barn_doom.c`: the engine's screen and keys, as a tiny web server (GPL-2.0-or-later, like the engine)
- `hub/game_doom.py`: starts one per TV, ports 8101 to 8108
- `hub/doom/art_*.py`, `make_barn_art.py`: every monster, weapon, wall and floor is drawn by this code; `merge_wad.py` puts them into Freedoom's file

## Playing together

Cluck and Dagger, Pecking Order and Crazy Goats first ask: **Play now**, **Create a lobby**, or **Join** one that's open.
In a lobby everybody sees who's there, and the one who made it starts the game. While a lobby is open, every TV's home
screen shows a tile to join it (within half a minute). Phones join at `http://HUB:8090/play/`. Several tables can run at
the same time. If the maker leaves, the next player becomes the host.

## How they work

- **On the Roku:** 16 games run in the TV app (`channels/roku-ai-ui/components/games/`), so there's no delay.
  `GameHost.brs` explains how to add one: write an object with `start`, `key` and `tick`, add it to `gameCreate`, and
  list it in `G` and `SECTIONS` in `hub/update_status.py`.
- **On the hub:** Cluck and Dagger, Pecking Order and Crazy Goats run in `hub/game_*.py`. TVs ask for the current
  view about once a second (`POST /api/games/<game>/<cmd>`), so several can play together. On a phone, open
  `http://HUB:8090/play/`.
- **The storyteller:** the adventure's rules and dice are plain Python. If Ollama runs on the hub, it adds a description
  of each room a few seconds later. Config: `"games": {"story_model": "qwen2.5:3b"}`; `""` turns it off.
- **Trivia questions** come from the [Open Trivia Database](https://opentdb.com/) (CC BY-SA 4.0), with a few built in for
  when it can't be reached.
- **Pictures** are drawn by `tools/make_game_images.py`, and the decks by `tools/make_cards.py`. The hub serves the decks
  at `/cards/<deck>/`.

## Credits

- **Classic deck:** Byron Knoll's vector playing cards, public domain, from
  [notpeter/Vector-Playing-Cards](https://github.com/notpeter/Vector-Playing-Cards) (commit `861b338`). The back is ours.
- **Monsters and rooms in the adventure:** tiles from Dungeon Crawl Stone Soup, CC0, from
  [crawl/tiles](https://github.com/crawl/tiles) (commit `a6ea165`), made bigger by `tools/make_rpg_images.py`. Tiles on
  that project's unknown-licence list aren't used.
- **Trivia questions:** [Open Trivia Database](https://opentdb.com/), CC BY-SA 4.0.
- Letters and chess pieces are drawn with the free DejaVu fonts.
- **Doom**: engine [doomgeneric](https://github.com/ozkl/doomgeneric) (GPL-2.0, from id Software's released source); levels, sounds and remaining pictures from [Freedoom](https://freedoom.github.io) 0.13.0 (BSD). Neither is copied into this repo; the build script downloads them.
