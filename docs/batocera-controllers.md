# Swap game controllers on a Batocera box from the TV

**Status:** setting player order tested on Batocera 43 (PCSX2 / PS2). The TV button is tested refusing while a game
runs. A full swap pressed from the TV is **untested**.

## The problem

With two controllers connected, for example a USB pad and a Bluetooth pad, Batocera gives player 1 to whichever
one the system found first. A one-player game then ignores the other pad, even though it works in the menus.
PCSX2 (PS2) is the easiest place to hit this: its player 1 is bound to the first pad, `SDL-0`.

## The fix

Set the order once in Batocera: **Main menu > Controller settings > Player 1 and Player 2**. Batocera saves it in
`/userdata/system/configs/emulationstation/es_settings.cfg` as `INPUT P1NAME`, `INPUT P1GUID`, `INPUT P2NAME` and
`INPUT P2GUID`, and hands it to every emulator.

## The button

`hub/batocera/swap-controllers` swaps the P1 and P2 entries and restarts the Batocera menu so the change takes.
It stops the menu before editing, because the menu keeps its settings in memory and could write the old order back.
If a game is running it does nothing and prints `game-running`, so it never closes a game you're in.

Install:

1. Copy `hub/batocera/swap-controllers` to the box as `/userdata/system/bin/swap-controllers` and `chmod +x` it.
   (`/userdata` survives Batocera updates.)
2. Let the hub log in: add the hub user's public key to `/userdata/system/.ssh/authorized_keys` on the box.
3. In the hub's `config.json`: `"batocera": {"host": "root@batocera.local"}`.
4. Add a button with id `swap-controllers`. To show who is player 1 on the button, use the state file the action
   writes (the first word of player 1's pad name, lowercased):

```json
{"id": "swap-controllers", "label": "Swap controllers",
 "state_file": "/srv/roku-ai-hub/state/controllers",
 "labels": {"xbox": "P1: Xbox", "logitech": "P1: Logitech"}}
```

The TV shows the result: "Player 1 is now: ..." or "Close the game first, then press Swap controllers".
