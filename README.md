# roku-ai-lab: Roku AI Hub

Turn a Roku TV into a home control screen, run from a computer in your house. Plus tested notes on controlling
Rokus from scripts and AI agents, because there isn't much practical writing on it.

**Website (easy version): https://soylentaquamarine.github.io/roku-ai-lab/**

> Not affiliated with, endorsed by or supported by Roku, Inc. "Roku" is a trademark of Roku, Inc. Only use this on
> devices you own or are allowed to control. Everything here is marked **tested** (with device and Roku OS version)
> or **untested**.

## What it is

Two parts:

1. **The hub** (`hub/`): a small server on a computer that stays on (Linux tested, Windows untested). It builds
   everything the TV shows, runs the buttons, watches websites and battery backups, runs a headless web browser for
   the TV, and has a **setup page** (`http://HUB:8090/setup/`) where you configure it all.
2. **The Roku AI Hub app** (`channels/roku-ai-shell`): installed on each TV **once**. It only remembers the hub's
   address. Each time it opens it downloads the TV screens (`channels/roku-ai-ui`) from the hub as a Roku
   *component library*, so new features never need a new install on the TV.
   Design notes: [docs/install-once-app.md](docs/install-once-app.md).

```
 Roku TV                                   Hub computer (port 8090)
 â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”  lib.zip        â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
 â”‚ Roku AI Hub app       â”‚ <â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€ â”‚ build_lib.py  (TV screens package)     â”‚
 â”‚  â”” screens from hub   â”‚  screen JSON    â”‚ update_status.py (every minute)        â”‚
 â”‚     home, menus,      â”‚ <â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€ â”‚ hub_server.py  (web server, buttons)   â”‚
 â”‚     UPS, browser...   â”‚  button presses â”‚ browser_service.py (headless Chromium) â”‚
 â”‚                       â”‚ â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€> â”‚ ups_collect.py (battery backups)       â”‚
 â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜                 â”‚ web/setup/     (setup page)            â”‚
                                            â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
```

## Status

Every outside tool and Roku feature this project uses, with links: [docs/building-blocks.md](docs/building-blocks.md).

| Feature | Where | Status |
|---|---|---|
| Install-once TV app: hub-address setup, loads screens from the hub, error/retry page | `channels/roku-ai-shell`, `hub/build_lib.py`, [docs/install-once-app.md](docs/install-once-app.md) | Tested on a Philips Roku TV, Roku OS 16.0.4 (app 1.0.1) |
| Home screen: clock, weather, status cards, buttons; menu pages; day/night themes | `channels/roku-ai-ui`, `hub/update_status.py` | Tested on the TV |
| Help page, Lights page (Home Assistant webhooks), on/off buttons with green/red state | `hub/update_status.py`, `hub/actions/` | Help and buttons tested on the TV; lights need your own Home Assistant |
| Local AI page (Ollama): loaded models, load/unload | `hub/ollama.py` | Tested with one Ollama computer |
| Swap controllers button for a Batocera game box (player 1 / player 2) | `hub/actions/swap-controllers.py`, `hub/batocera/`, [docs/batocera-controllers.md](docs/batocera-controllers.md) | Setting the order tested (Batocera 43); button tested refusing while a game runs; a full swap from the TV not yet tested |
| Network diagrams (Mermaid) on the TV | `/diagrams/<name>.html` | Tested on the TV |
| Debug log from the TV, switched on from the hub | setup page, `/api/tvlog/view` | Tested |
| Roku Smart Home bulbs and plugs | [docs/roku-smart-bulbs.md](docs/roku-smart-bulbs.md) | **Untested** (client installed, not signed in yet) |
| Setup page: TVs, home buttons, menu pages, bookmarks, weather, websites, raw JSON, restart TVs | `hub/web/setup/` | Tested in Chromium |
| Battery backup (UPS) page, no drivers | `hub/ups`, [docs/ups-on-roku.md](docs/ups-on-roku.md) | Tested (two Vertiv Liebert PST5, Linux only) |
| Clickable web browser on the TV (hub runs Chromium, TV shows it) | `hub/browser`, [docs/remote-browser.md](docs/remote-browser.md) | Hub tested; TV side untested |
| Full-screen detail pages from one JSON file | [docs/detail-screens.md](docs/detail-screens.md) | Tested on the TV (UPS page) |
| Website screenshot previews | `hub/preview.py` | Tested (Linux) |
| Hub installer for Linux (systemd) | `hub/linux/install.sh` | Tested on Arch Linux |
| Hub installer for Windows (scheduled tasks) | `hub/windows/install.ps1` | **Untested** |
| Control a Roku over the network (ECP): device info, key presses, launch | [docs/ecp.md](docs/ecp.md) | Tested |
| Developer mode and sideloading | [docs/developer-mode.md](docs/developer-mode.md), `tools/` | Tested |

## Download

```bash
git clone https://github.com/SoylentAquamarine/roku-ai-lab
cd roku-ai-lab
```

Or use **Code > Download ZIP** on GitHub and unzip it. To get updates later: `git pull`, then run the installer
again (it keeps your settings).

## Install the hub

### Linux (tested on Arch; any systemd distro should work)

Needs Python 3.9+. The remote browser also downloads Playwright and Chromium (~150 MB); add `NO_BROWSER=1` to skip.

```bash
sudo bash hub/linux/install.sh
```

What it does: copies the hub to `/srv/roku-ai-hub`, packages the TV screens (`www/roku/lib.zip`), makes a Python
venv for the browser, and starts these systemd units (prefix `roku-` by default):

| Unit | Job |
|---|---|
| `roku-hub.service` | web server on port 8090: TV screens, buttons, setup page, API |
| `roku-browser.service` | headless Chromium on 127.0.0.1:8091 for the TV's web browser |
| `roku-status.timer` | rebuilds the TV screens every minute |
| `roku-ups.timer` | reads USB battery backups every minute (runs as root to read `/dev/hidraw*`) |
| `roku-preview.timer` | refreshes website screenshots someone is viewing |
| `roku-lid.service`, `roku-morning.timer` | optional: keep a laptop awake with the lid shut; morning routine |

Options: `HUB_BASE=/path`, `HUB_NAME=prefix`, `HUB_USER=user`, `HUB_CONFIG=my-config.json`, `NO_BROWSER=1`.

### Windows 10/11 (untested)

Install Python 3.9+ from python.org (tick "Add python.exe to PATH"), then in PowerShell **as Administrator**:

```powershell
powershell -ExecutionPolicy Bypass -File hub\windows\install.ps1
```

It installs to `C:\roku-ai-hub`, creates scheduled tasks (server and browser at startup, screens every minute) and
opens port 8090 for the Private network profile. UPS monitoring isn't available on Windows yet. Please report
what happens in an issue.

## Install the TV app (once per TV)

1. **Developer mode:** on the physical remote press Home Ã—3, Up Ã—2, Right, Left, Right, Left, Right. Accept and set a
   developer password. ([details](docs/developer-mode.md))
2. **Sideload** from Windows:
   ```powershell
   .\tools\build-channel.ps1 -Channel channels\roku-ai-shell
   .\tools\sideload.ps1 -Roku ROKU_IP -Zip build\roku-ai-shell.zip
   ```
   From Linux/macOS: `cd channels/roku-ai-shell && zip -r ../../roku-ai-shell.zip .`, then upload it at
   `http://ROKU_IP` (user `rokudev`) or with
   `curl --digest -u rokudev -F mysubmit=Install -F archive=@roku-ai-shell.zip http://ROKU_IP/plugin_install`.
3. **Point it at the hub:** the app asks for the hub address (e.g. `192.168.1.50:8090`), checks `/api/health`, and
   saves it on the TV. Or set it over the network:
   `curl -X POST "http://ROKU_IP:8060/launch/dev?server=http://HUB_IP:8090&screen=living-room"`.

A Roku in developer mode holds one sideloaded app; installing this replaces any other.

## Configure and use

Open **`http://HUB_IP:8090/setup/`** on any phone or computer on your network:

- **TVs:** a screen id (e.g. `living-room`), a name, and the Roku's address (so the hub can restart the app).
- **Home screen** and **menu pages:** buttons with a label and a type (see below). Menu pages open from a button;
  Back returns.
- **Web browser:** home page and bookmarks.
- **Weather** (town, latitude, longitude; free Open-Meteo, no key) and **websites to watch**.
- **Advanced:** the whole `config.json` as text, for settings without a form yet (UPS names, Home Assistant webhooks,
  morning routine). Example: [hub/config.example.json](hub/config.example.json).
- **Restart the app on the TVs:** makes every TV reload, which picks up new screens after an update.

Button types:

| Type | `id` in config.json | The TV |
|---|---|---|
| Run an action | `day-mode` | runs `actions/day-mode.py` on the hub (add your own scripts there) |
| Menu page | `menu:status` | opens menu page `status` |
| Detail page | `screen:ups` | full-screen page from `www/roku/ups.json` |
| Website preview | `preview:example.com` | screenshots of a site in "websites to watch" |
| Web browser | `browser:` or `browser:https://...` | the clickable browser |
| Game | `game:2048` | a game; `menu:games` lists them all ([docs/games.md](docs/games.md)) |
| TV app setup | `setup:` | the app's hub-address screen |

Remote control: arrows and OK pick buttons, Back goes back (exits on the home screen), **\*** on the home screen
opens the app's own menu (reload, change hub address). In the browser: arrows move the pointer, OK clicks, << >>
scroll, Instant Replay goes back a page, \* opens bookmarks/typing/address, Back leaves. Roku TVs can't use USB or
Bluetooth keyboards, so long typing works best from the setup page's "TV browser remote".

## Mirror it / make your own

1. **Fork** this repo on GitHub (or clone it anywhere).
2. Change what you want:
   - TV screens: `channels/roku-ai-ui` (BrightScript/SceneGraph). Check with
     `npx bsc --rootDir channels/roku-ai-ui --createPackage false` before deploying.
   - Hub: `hub/*.py`, actions in `hub/actions/`, setup page in `hub/web/setup/`.
3. Re-run the hub installer, then press **Restart the app on the TVs**. The TV app itself never needs reinstalling
   unless you change `channels/roku-ai-shell`.
4. The website is `docs/` (GitHub Pages: Settings > Pages > branch `main`, folder `/docs`).

## Security

The hub has **no login**. Run it only on your own home network and never forward port 8090 to the internet. The
setup page can change every setting, and the browser service can open any web address.

## Repo layout

| Path | What's in it |
|---|---|
| `channels/roku-ai-shell/` | The install-once TV app |
| `channels/roku-ai-ui/` | The TV screens, served by the hub as a component library |
| `channels/hello-ai/` | The first test app (2026-12-17) |
| `hub/` | The hub: server, screens builder, UPS, browser, setup page, installers ([hub/README.md](hub/README.md)) |
| `tools/` | Windows scripts to build and sideload an app |
| `docs/` | The website, design notes and the [findings log](docs/findings.md) |
| `AGENTS.md` | Rules for AI agents working in this repo (privacy, testing, changelog) |

## Quick ECP test (no app needed)

On the Roku: **Settings > System > Advanced system settings > Control by mobile apps > Enabled** (Roku OS 14.1+).

```bash
curl http://ROKU_IP:8060/query/device-info
curl -X POST http://ROKU_IP:8060/keypress/Home
```

## Contributing

Issues and pull requests are welcome, especially results from Roku models, OS versions and hub computers we don't
have (Windows!). Say which device, Roku OS version and settings you tested with.

## License

MIT, see [LICENSE](LICENSE).

## Changelog
Append only. Newest at the bottom. Format: date time (time zone) | agent | reference | what changed | files | result.

- 2026-12-17 15:00 (America/New_York) | claude-chat | AI-HQ tasks 2026-12-15-roku-exploration, 2026-12-17-roku-ai-dashboard | Created the public repo and first docs from findings already tested on a Philips Roku TV (Roku OS 16.0.4): ECP queries and keypresses, the "Control by mobile apps" requirement, developer mode. Set up GitHub Pages from `docs/`. | README.md, AGENTS.md, LICENSE, .gitignore, docs/index.md, docs/ecp.md, docs/developer-mode.md, docs/findings.md, docs/_config.yml, tools/README.md | Done. Sideloading, desktop app and dashboard not started.
- 2026-12-17 15:15 (America/New_York) | claude-chat | AI-HQ task 2026-12-17-roku-ai-dashboard | Added the first sideloaded channel and its build and install scripts. Installed it on a Philips Roku TV (Roku OS 16.0.4): it opened through ECP /launch/dev and reported as app id dev. | channels/hello-ai/*, tools/build-channel.ps1, tools/sideload.ps1, docs/findings.md, docs/ecp.md, docs/developer-mode.md, README.md | Worked on the first try.
- 2026-12-17 15:35 (America/New_York) | claude-chat | AI-HQ task 2026-12-17-roku-ai-hub | Added channels/display-app v0.2.2: pulls a JSON screen from a home server, with a clock, weather, status cards and action buttons. Tested on a Philips Roku TV (Roku OS 16.0.4): the screen loads, the /input refresh works, and a button press ran an action on the server. The first build didn't compile because box/val are reserved words. | channels/display-app/*, docs/findings.md, README.md | Working. The public server (roku-ai-hub) is planned next; see the AI-HQ task.
2026-12-19 00:40 (EST) | claude-laptop | UPS page | Added hub/ups (UPS reader, collector, pusher), screen: detail pages in display-app v0.4.0, docs/ups-on-roku.md, docs/detail-screens.md, findings entry | hub/ups/*, channels/display-app/*, docs/* | hub tested on two Liebert PST5; TV page untested
2026-12-19 02:10 (EST) | claude-laptop | remote browser + hub cleanup | Remote browser (hub/browser), setup page (hub/web), menus and bookmarks from config, app v0.5.0, hub moved into this repo with Linux installer and untested Windows installer | hub/*, channels/display-app/*, docs/remote-browser.md | hub tested on Arch; TV side and Windows untested
2026-12-19 16:20 (EST) | claude-laptop | install-once app | channels/display-app split into roku-ai-shell (sideloaded once) and roku-ai-ui (component library served by the hub); hub build_lib.py, /api/tvs/restart, full config API; setup page edits TVs, buttons, menus, bookmarks, weather, sites, raw JSON | channels/*, hub/*, docs/install-once-app.md | hub tested on Arch; TV untested
2026-12-19 16:40 (EST) | claude-laptop | docs | Rewrote the website home page (docs/index.md) in plain language with step-by-step setup; rewrote README with install, use, mirror and security sections; updated tools/README and developer-mode for roku-ai-shell | README.md, docs/index.md, docs/_config.yml, docs/developer-mode.md, tools/README.md | docs only
2026-12-19 16:35 (EST) | claude-laptop | first TV test of the install-once app | App 1.0.1 (setup-page fix, library retries, built-in screens fallback); library URL without query string (that was the failure); focus fix for the browser; debug logging from config; Help page and default Help menu with management links; Lights page and go-to-bed/lights actions; file_cards | channels/*, hub/*, docs/findings.md | install-once app tested on the TV
2026-12-19 22:35 (EST) | claude-chat | docs | Added docs/building-blocks.md (every tool and Roku feature used, with links), docs/roku-smart-bulbs.md (untested), ECP inputs and limits; status table updated to what's been tested | docs/*, README.md | Done
2026-12-19 22:45 (EST) | claude-chat | privacy pass | Removed the owner's name and personal names from docs, license holder now the GitHub handle, TV app images now say Roku AI Hub; repo description and topics updated | AGENTS.md, LICENSE, README.md, docs/findings.md, hub/update_status.py, channels/roku-ai-shell/images/* | Done
2026-12-20 14:40 (EST) | claude-chat | 10-foot TV redesign | Screens redesigned for TV viewing: full-width header, pressable tile grid (cards merge into their tile), pressable status shelf, controls bar on the right (Day / Night toggle, VM), rounded 9-patch tiles with a focus glow and gradient background (tools/make_images.py). New pages: Websites, device pages (System, Services, Network, then apps such as VirtualBox, the order every device follows), AI services (hub/ai_services.py) with a Claude usage collector (hub/usage/claude_usage.py, unofficial Claude Code usage query) and POST /api/ai-services/<name>; menus show only their own cards ("cards"); Mermaid diagrams font 20 px, node padding 4, sized to the TV browser's 1280 px width | channels/roku-ai-ui/*, hub/*, tools/make_images.py | tested on a Philips Roku TV; Windows hub still untested
2026-12-20 21:35 (EST) | claude-chat | swap controllers | New Swap controllers button: swaps player 1/2 on a Batocera box over SSH, refuses while a game runs, shows who is player 1; docs page, hub README section, status row, web page feature row, findings (findings and this entry added in a second commit after 8121b06) | hub/actions/swap-controllers.py, hub/batocera/swap-controllers, docs/batocera-controllers.md, docs/index.md, docs/findings.md, hub/README.md, README.md | order fix tested on Batocera 43; refusal tested; full swap from the TV untested
2026-12-23 12:45 (EST) | claude-chat | lights | Light buttons control Roku Smart Home bulbs directly: scenes, a page per light, sign-in from the TV's browser; typed text no longer goes to the TV debug log | hub/roku_lights.py, hub/actions/light*.py, hub/actions/go-to-bed.py, hub/actions/morning.py, hub/hub_server.py, hub/update_status.py, hub/browser/browser_service.py, Browser.brs, docs | tested with a fake Roku service; real bulbs untested
2026-12-23 13:05 (EST) | claude-chat | games, pointer, lights | Games card with 19 barnyard games (16 on the Roku; adventure, trivia and chess on the hub, shared by every TV and by phones at /play/); browser pointer is an arrow, moves in small steps and snaps to links and buttons; Swap controllers finds the Batocera box by name; merged the lights controls (see their own entry) | channels/roku-ai-ui/*, hub/*, tools/make_game_images.py, docs/games.md, docs/findings.md | tested in a simulator and on the hub's Python; not yet on a real TV
2026-12-23 13:10 (EST) | claude-chat | Roku account on the setup page | Sign in to Roku for the lights from a computer, see whether it's signed in, forget the login; Game button type | hub/web/setup/index.html, hub/hub_server.py, hub/roku_lights.py, docs/roku-smart-bulbs.md | page tested in Chromium with a made-up login; real sign-in untested (Roku's page uses reCAPTCHA and may refuse the hub's browser)
2026-12-23 13:00 (EST) | claude-chat | first TV test | Chess crash fixed; Coop Invaders follows the classic rules (55 hens, slow start and speed-up, hay barricades, one shot, bonus pig, faster waves); entries above marked 13:05 and 13:10 were written before 12:53 | channels/roku-ai-ui/components/*, docs/findings.md | simulator only so far
2026-12-23 13:07 (EST) | claude-chat | Cards | Cards section with Crazy Goats (several TVs), Haystack Solitaire, Barn Poker, Foxy 21 and High Hen Low Hen; four decks with one choice for all; familiar names in brackets; goal and buttons on separate, bigger lines; Skunk Patrol clears around a number; Farmer Says waits before its first flash | channels/roku-ai-ui/*, hub/game_cards.py, hub/web/cards, tools/make_cards.py, docs/games.md | tested in the simulator, not yet on the TV
2026-12-23 13:20 (EST) | claude-chat | sections and picture tiles | Games split into Arcade, Board, Card, Puzzle and Play Together; tiles have colours and animals ("pics" and "tint" on a button); end-of-game news beside the board; chess off the menus | channels/roku-ai-ui/*, hub/update_status.py, docs/games.md | tested in the simulator
2026-12-23 13:20 (EST) | claude-chat | lobbies | Play now / create a lobby / join for the shared games, Join tiles on the home screen, separate tables; the flying pig goes to heaven when hit | hub/game_hub.py, hub/update_status.py, channels/roku-ai-ui/*, tools/make_game_images.py, docs/games.md | lobby rules tested in Python and with two simulated TVs
2026-12-23 13:30 (EST) | claude-chat | adventure pictures | Rooms and monsters from Dungeon Crawl Stone Soup's CC0 tiles; heroes and monsters face each other on the screen | tools/make_rpg_images.py, hub/game_rpg.py, channels/roku-ai-ui/* | tested in the simulator
2026-12-23 13:47 (EST) | claude-chat | Doom | Doom on the home screen: the engine runs on the hub, Freedoom levels, own barnyard art (690 walls, all monsters, weapons, items, floors, skies) | hub/doom/*, hub/game_doom.py, hub/hub_server.py, hub/update_status.py, channels/roku-ai-ui/*, docs/games.md, docs/findings.md | first version played on the TV by the owner; barnyard art tested in the simulator, all 36 levels start
2026-12-23 14:25 (EST) | claude-chat | owner's list after playing | Sound effects for all games and Doom (made by tools/make_sounds.py); When Pigs Fly has 16 kinds of farm posts, two or three per level, blending between levels; Coop Invaders' hens face where they walk; Doom moved under Games, with a controls, episode and difficulty screen, separate door button and fixed stuck buttons; games no longer see-through at night; docs/games.md rewritten with screenshots, new docs/doom.md | channels/roku-ai-ui/*, hub/*, tools/make_sounds.py, tools/make_game_images.py, docs/* | tested in the simulator; sounds not heard yet, nothing in this entry confirmed on the TV
