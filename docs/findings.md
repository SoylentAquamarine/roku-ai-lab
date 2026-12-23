---
title: Findings log
---

# Findings log

Every experiment, in order, including the ones that failed. Append only: add new entries at the bottom, never edit old ones.

Format: **date | device and Roku OS | what we tried | what happened**

---

**2026-12-15 | Philips 60" Roku TV (60PQL7656/F7), Roku OS 16.0.4 | ECP from a Windows laptop on the same Wi-Fi**
- `GET :8060/query/device-info` worked with no password.
- `POST :8060/keypress/Home`, `PowerOff` and `PowerOn` worked once **Control by mobile apps** was set to **Enabled**. Without that setting, button presses return **HTTP 403**.

**2026-12-15 | same TV | Developer mode**
- The remote sequence (Home Ã—3, Up Ã—2, Right, Left, Right, Left, Right) opened the developer settings. After setting a password, the developer web server answered on port 80 and asked for the `rokudev` login.

**2026-12-15 | home network | Finding Rokus**
- A network scan found 8 devices with Roku-made MAC addresses. The Philips TV wasn't one of them: its Wi-Fi chip is from another maker. Lesson: identify Rokus by asking `:8060/query/device-info`, not by MAC vendor.

**2026-12-17 | Philips 60" Roku TV (60PQL7656/F7), Roku OS 16.0.4 | First sideloaded channel (channels/hello-ai)**
- Built the zip with `tools/build-channel.ps1` (forward-slash paths, manifest at the root) and installed it with `tools/sideload.ps1`: a digest-authenticated POST to `http://ROKU_IP/plugin_install` as `rokudev`, run by the owner, who typed the password.
- The channel installed as `roku-ai-lab Hello` v0.1.1. `POST :8060/launch/dev` opened it, and `GET :8060/query/active-app` then reported it with app id `dev`. `GET :8060/query/apps` also lists it under id `dev`.
- From the home screen to the app running: about 10 seconds.

**2026-12-17 | Philips 60" Roku TV, Roku OS 16.0.4 | Display app that pulls JSON from a home server (channels/display-app)**
- The app loads `<server>/roku/<screen>.json` in a Task node (roUrlTransfer), redraws every `refresh_seconds`, and shows a clock, weather, status cards, a message and buttons (ButtonGroup).
- Settings passed as launch parameters (`POST :8060/launch/dev?server=...&screen=...`) are saved in the registry, so opening the app from the remote reuses them.
- `POST :8060/input?cmd=refresh` reached the running app (roInputEvent) and made it reload right away.
- Pressing a button with the remote sent `POST <server>/api/action/<name>`, and the server ran it. Driving the remote over ECP (`keypress/Right`, `keypress/Select`) works for testing the buttons.
- Gotcha: `box` and `val` are built-in function names in BrightScript. Using them as variable names fails to compile with `Builtin function call expected (&h9d)`. The compile errors were readable on the debug console, TCP port **8085**.

**2026-12-18 | Philips 60" Roku TV, Roku OS 16.0.4 | Viewing live websites on a Roku (no browser)**
- The home server screenshots the site with headless Firefox (`firefox --headless --screenshot --window-size=1920`, about 2 s for a full page), cuts it into 1920x1080 JPEG pages with ImageMagick, and the app shows them in a full-screen Poster. Up and Down change pages; Back returns to the dashboard.
- While a site is on screen, the app polls its `index.json` every 10 s, and the server re-captures any site viewed in the last 30 min every minute. Changes deployed to the live site show up on the TV by themselves.
- Adding `?v=<version>` to the image URL makes the Poster load the new screenshot instead of a cached one.

**2026-12-19 | hub (Arch Linux) + Batocera box, two Vertiv Liebert PST5 | UPS status page (hub/ups, docs/ups-on-roku.md)**
- Read both UPSes with no driver by parsing their HID report descriptors from `/dev/hidraw*` (pages 0x84/0x85) and HIDIOCGFEATURE. Tested.
- Liebert values need vendor scaling (voltages in hundredths, transfer voltages in 10^-7). Tested.
- The second machine pushes readings to the hub (`POST /api/ups/<name>`) every minute; the hub logs history for 30 days and writes `www/roku/ups.json`. Tested.
- New app feature: buttons with id `screen:<name>` open `/roku/<name>.json` as a full-screen page (docs/detail-screens.md). **Untested on the TV** (not sideloaded yet).
- Gotcha: PowerShell -> ssh dropped the backslash in `sed "s/\r$//"`, which then deleted every trailing `r` in our Python files.

**2026-12-19 | hub on Arch Linux | Remote web browser (hub/browser, docs/remote-browser.md)**
- Headless Chromium through Playwright (Python) in a venv; `playwright install chromium` downloads Chrome Headless Shell (~130 MB). Opening a page, scrolling and a 1280x720 JPEG screenshot (~130 KB) each took about a second. Tested on the hub.
- TV side (cursor, OK to click, * menu, Roku keyboard dialog) in app v0.5.0: **untested on the TV**.
- Roku TVs can't use USB or Bluetooth keyboards. Workaround: the hub's setup page doubles as a phone keyboard and touch pad for the TV browser.
- App is now a thin shell: home page buttons, `menu:` pages and bookmarks all come from the hub's config.json, so changing them needs no sideload.
- Hub reorganized for others to install: `hub/linux/install.sh` (tested on Arch) and `hub/windows/install.ps1` (**untested**).

**2026-12-19 | Install-once app (channels/roku-ai-shell + channels/roku-ai-ui, docs/install-once-app.md)**
- The TV screens are now a SceneGraph component library the hub serves (`/roku/lib.zip`, version in `/roku/lib.json`). The sideloaded app only holds hub-address setup, an error page and a small * menu. **Untested on a TV.**
- BrighterScript (`npx bsc`) caught two things the TV would have rejected or mishandled: a function call whose arguments ran onto a second line, and a function named `run` (a built-in name; renamed `doRequest`). Worth running before every sideload.
- `build_lib.py` hashes the library with Windows line endings normalized, so a build on Windows and on Linux get the same version.

**2026-12-19 16:20 | Philips 60" Roku TV, Roku OS 16.0.4 | First run of the install-once app (v1.0.0)**
- The app installed and started. Bug: with no hub saved, the setup page showed no message or buttons (setting a field to the value it already has fires no observer). Fixed in 1.0.1 with an explicit start command.
- Sent the hub address with ECP `POST :8060/input?server=...`: the app fetched `lib.json` but the ComponentLibrary went straight to `failed` **without ever requesting lib.zip** (hub log). Cause unknown; the URL had a `?v=` query. 1.0.1 tries `lib-<version>.zip` then `lib.zip`, reports each step to the hub's log (`GET /api/tvlog?m=...`), and falls back to a copy of the screens built into the app.

**2026-12-19 16:23-16:35 | Philips 60" Roku TV, Roku OS 16.0.4 | Install-once app works (1.0.1)**
- **Tested:** the ComponentLibrary loaded from `http://HUB:8090/roku/lib-<version>.zip` (`ready` in about a second) and the home screen, menus and UPS page ran from it. The earlier URL `lib.zip?v=<version>` failed instantly without any download: **don't put a query string in a ComponentLibrary uri.**
- **Tested:** changing the screens on the hub and pressing "Restart the app on the TVs" (ECP Home + launch/dev) brought the new version to the TV with no sideload.
- Bug found in testing: in the web browser, OK pressed the home screen's button underneath. Cause: the screens are now a **Group** inside the app's Scene, and a Group doesn't take remote focus unless its `focusable` field is true. Fixed in the library (no sideload).
- Added debug logging switched from the hub (config `debug`; setup page checkbox): the TV sends each step to `GET /api/tvlog?m=...`, readable at `/api/tvlog/view`.

**2026-12-19 16:40 | hub | Mermaid diagrams on the TV**
- `/diagrams/<name>.html` renders `diagrams/<name>.mmd` with Mermaid 11 (dark theme). In headless Chromium it takes a few seconds to draw; a screenshot right after load is blank. The TV browser refreshes its picture every few seconds, so the diagram appears on its own.

**2026-12-19 22:30 | hub on Arch Linux | Roku Smart Home bulbs (docs/roku-smart-bulbs.md)**
- No official API; Home Assistant's Roku integration covers TVs only. The unofficial `roku-smarthome` client (pip, MIT) uses the my.roku.com website's cookie: sign in in a browser, copy the Cookie header from DevTools, paste into `roku-smarthome login`. Installed in the hub venv. **Sign-in and bulb control not tested yet.** Cameras: listed only, no video.


**2026-12-20 21:30 | Batocera 43 (PCSX2) and hub on Arch Linux | Swap controllers button (docs/batocera-controllers.md)**
- With a USB pad and a Bluetooth pad, Batocera gave player 1 to the pad found first (the USB one); PCSX2 binds Pad1 to `SDL-0`, so the PS2 game ignored the Bluetooth pad while menus worked. Fixed by setting `INPUT P1`/`P2` NAME and GUID in es_settings.cfg with the menu stopped; the next launch passed the Bluetooth pad as `-p1guid` and the game took it. Tested.
- `hub/batocera/swap-controllers` swaps P1/P2 and restarts the menu; the hub action runs it over SSH. Tested: refusing while a game runs (TV message). A full swap pressed from the TV is untested.

**2026-12-23 | hub code, no device | Light buttons control Roku Smart Home bulbs (hub/roku_lights.py)**
- All on, all off, dim, sunrise, go to bed and one page per light, through the unofficial `roku-smarthome` client. Tested against a fake service only. **Real bulbs and signing in on the TV: untested.**
- The TV debug log used to record text typed into the web browser. It now logs "(text not logged)".

**2026-12-23 | brs-node 2.7.3 (BrightScript simulator) and the hub's Python | Games (docs/games.md)**
- All 19 games opened, took remote keys and drew correctly in the simulator, including the adventure with two simulated TVs in one party. **Untested on a real Roku** when this was written, so speed on a TV is unknown (the 3D maze is the heaviest).
- Chess rules: legal moves, check and resulting positions matched python-chess on 17,755 random positions. Tested.
- Adventure balance: 400 simulated games per party size; a sensible player wins about 60% alone, about 80% in a party. Tested.
- qwen2.5:3b on the hub laptop writes about 8 tokens a second, plus about 5 s to load. Too slow to wait for, so the rules run in plain Python and the AI's description appears a few seconds later.
- The simulator doesn't know `font:BoldSystemFontFile`; the test copy used a font file instead.
- Web browser pointer: one tap used to jump about 95 px (13 px at once, then a step every 50 ms while the tap lasted). Now a tap is 8 px, holding glides after 0.25 s, and the pointer snaps to the middle of a nearby link or button. The snapping was tested in Chromium; **untested on the TV**.

**2026-12-23 | hub on Arch Linux | Finding a device by name**
- The hub has no mDNS service running, so `batocera.local` didn't resolve. `hubutil.lookup_local()` asks the network itself (one multicast DNS question) and got the address in 0.03 s. Swap controllers uses it, so a new address no longer breaks the button. Tested: the lookup and the SSH login; a full swap from the TV is untested.

**2026-12-23 12:55 | Philips Roku TV, Roku OS 16.0.4 | First games on a real TV**
- Coop Invaders, Cluck and Dagger, Pecking Order, Duck Parade, 2048 Eggs and Egg Crate opened on the TV from the hub's library, no sideload. Tested by the owner.
- Barnyard Chess froze the app. Likely cause: `if node.color <> "0x..."`. A real Roku gives a node's colour back as a number and stops on the comparison; the simulator gives back text, so it passed there. Fixed by keeping the colours in an array. **Never compare a node's colour with a string.**

**2026-12-23 13:45 | Philips Roku TV, Roku OS 16.0.4 | Video from the hub as single pictures (Doom)**
- Three posters taking turns, each loading the next 640 x 400 JPEG (about 50 KB) from the hub: **48 to 58 pictures a second** on the TV over about five minutes of play, none failed. Tested by the owner. Key presses ride along in the picture's address, so no extra requests are needed.
- The TV keeps pictures by address: addresses must never repeat, or an old picture comes back (seen in the simulator).
- BrightScript on this TV: 20,000 four-byte reads from a byte array in 40 ms, 100,000 simple sums in 26 ms. A Doom converted to BrightScript (wasm2brs) does millions of such steps per picture, so it would need seconds per picture. That is an estimate from these two numbers; the converted Doom itself was not run.

**2026-12-23 14:25 | Philips Roku TV, Roku OS 16.0.4 | Doom's stuck buttons**
- On the TV, Doom opened its menu by itself and Left / Right sidestepped instead of turning (reported by the owner; it wasn't seen in the simulator). Cause: `barn_doom.c` compared millisecond clocks as signed 32-bit numbers with 0 as "never tapped". The hub had been up 75 days, so its clock was past that range and every button counted as tapped. A computer that's just been started doesn't show it. Fixed; not yet confirmed on the TV.
- The menu's skull left trails on the TV. Not reproduced afterwards; the episode is now chosen in the TV app, so that menu no longer appears.

**2026-12-23 14:25 | Roku's documentation and forums | Sounds and two buttons at once**
- [SoundEffect](https://developer.roku.com/dev/docs/soundeffect): WAV (PCM) from the app or a server, four at a time; one that hasn't finished downloading stays silent. Used for all game sounds. Untested on the TV; the simulator doesn't play them.
- Forum posts disagree on whether a Roku remote can report two buttons held together. Doom's sidestep works both ways (hold Replay, or << >> alone), and with `"debug": true` the TV log notes when two buttons arrive at once.
- In night mode the menu showed through the games: a group's opacity applies to each thing in it. Fixed with a black sheet behind (tested in the simulator).
