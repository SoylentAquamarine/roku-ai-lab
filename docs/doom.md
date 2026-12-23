---
title: Barnyard Doom
---

# Doom on a Roku, barnyard edition

You're a cow in a straw hat with a corn-cob gun. The farm is possessed. This is the real Doom engine, playing the free
[Freedoom](https://freedoom.github.io) levels (four episodes, 36 levels) on a Roku TV with the ordinary remote.

![A possessed farmer](images/games/doom-farmer.jpg)
![Red barn walls](images/games/doom-barn.jpg)

## Does it really run on the Roku?

Honestly: no. The game runs on the **hub** (a computer in your house), and the Roku shows its pictures and sends back your
button presses. On our TV it shows **48 to 58 pictures a second**; the original Doom drew 35.

Could it run on the Roku itself? Someone did convert Doom's code to Roku's own language, BrightScript, with
[wasm2brs](https://github.com/MotleyCoderDev/wasm2brs). We didn't run it. We measured how fast our TV does the kind of steps it needs:
20,000 memory reads take 40 ms. Doom needs millions of steps for every picture, so we estimate seconds per picture.

## Controls

![The controls screen](images/games/doom-controls.jpg)

| Button | What it does |
|---|---|
| Up / Down | Walk forward and back; you start running after a moment |
| Left / Right | Turn |
| OK | Shoot. After dying: start the level again |
| Play | Open doors, press switches. Walking into a door opens it too |
| Hold Instant Replay + Left / Right | Sidestep |
| Rewind / Fast forward | Sidestep with one thumb, for remotes that only send one button at a time |
| \* | Next weapon |
| Back | Leave. The game pauses and waits 15 minutes |

This screen comes up before every game. Pick **Keep playing**, or a new game: Left / Right on the first line choose the episode
(Outpost Outbreak, Military Labs, Event Horizon, Double Impact), on the second the difficulty, and OK starts.

## Who's who

![The cast](images/games/doom-cast.png)

| In Doom | On the farm |
|---|---|
| You | A cow, also in the status bar |
| Zombie | A possessed farmer with a pitchfork |
| Shotgun guy | A scarecrow with a shotgun |
| Imp | A chicken that throws flaming eggs |
| Pinky | A charging hog |
| Lost soul | A burning pumpkin |
| Cacodemon | A floating cow's head |
| Baron of Hell | A bull |
| Cyberdemon | A very large bull with a steel leg and a cannon |
| Spider mastermind | A hen on six mechanical legs |

| Weapon | On the farm |
|---|---|
| Fist | Hooves |
| Pistol | Corn cob |
| Shotgun | Double-barrelled shotgun |
| Chaingun | Six spinning corn cobs |
| Rocket launcher | Pumpkin cannon |
| Chainsaw | Chainsaw |
| Plasma gun | Milk sprayer |
| BFG | Cowbell |

Health is milk, armour is a barrel, ammunition is corn and pumpkins, keys are cowbells and horseshoes. The walls are barn
boards, hay, field stone and tin; the monsters moo, squawk and squeal.

## Set it up

On the hub, after installing it:

```bash
bash hub/doom/build.sh /srv/roku-ai-hub/doom
```

It needs `gcc`, `git`, `curl` and Python with `numpy`. It downloads the engine and the levels, compiles, draws all the art, makes the
sounds, and takes a minute or two. The **Doom** tile then appears on the Games page. Tested on Arch Linux; not on Windows.

## How it works

1. **The engine.** [doomgeneric](https://github.com/ozkl/doomgeneric) is Doom's code with six gaps for a new computer to fill in.
   `hub/doom/barn_doom.c` fills them in with a tiny web server.
2. **Pictures out, buttons in.** The TV asks for `/f.jpg?k=<buttons held>&p=<buttons tapped>` and gets the newest picture. The
   buttons ride along in the address, so they need no messages of their own. Three picture boxes take turns on the TV: one shows,
   two load.
3. **Sounds.** The TV keeps a second request open (`/s?n=...`). When Doom makes a sound, its name and volume come back, and the TV
   plays that WAV file.
4. **One game per TV,** on ports 8101 to 8108 (`hub/game_doom.py`). When a TV stops asking for pictures, its game stands still.
5. **The art.** Every monster is a small 3D model made of balls and limbs (`art_models.py`). `art_render.py` turns it to Doom's
   eight angles and lights it. `art_walls.py` paints 690 walls, the floors and four skies by rule. `merge_wad.py` puts
   1,627 pictures into Freedoom's file.

Things that caught us out are in the [findings log](findings.md).

## Credits

- **Engine:** [doomgeneric](https://github.com/ozkl/doomgeneric), GPL-2.0, from the source code id Software released.
  `barn_doom.c` is GPL-2.0-or-later too.
- **Levels, remaining pictures and sounds:** [Freedoom](https://freedoom.github.io) 0.13.0, BSD licence.
- **JPEG writer:** [stb_image_write](https://github.com/nothings/stb), public domain.
- None of these are copied into this repo; the build script downloads them. The barnyard art and voices are ours.
- "Doom" is a trademark of its owner. This is a free fan project, not made or endorsed by them or by Roku.
