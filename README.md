# roku-ai-lab

Field notes, tested commands and small tools for controlling Roku TVs and streaming players from scripts and AI agents.

There isn't much practical writing on this, so this repo records what we actually try on real Roku devices: what works, what doesn't, which settings it needs, and on which Roku OS version. Everything here is tested on hardware unless it's clearly marked **untested**.

Website: https://soylentaquamarine.github.io/roku-ai-lab/

> Not affiliated with, endorsed by or supported by Roku, Inc. "Roku" is a trademark of Roku, Inc. Only use these techniques on devices you own or are allowed to control.

## What works so far

| Capability | How | Status |
|---|---|---|
| Read device info, installed apps, what's on screen | ECP `GET :8060/query/...` | Tested |
| Press remote buttons (Home, power on/off, ...) | ECP `POST :8060/keypress/<key>` | Tested |
| Turn on developer mode | Remote button sequence | Tested |
| Sideload and open a custom channel | `tools/sideload.ps1`, then ECP `/launch/dev` | Tested |
| Desktop control app | Planned | Not started |
| Heads-up display that pulls JSON from a home server, with buttons that run actions | `channels/roku-ai-ui` | Tested (first version) |
| **Install-once TV app**: loads its screens from the hub, set up from a web page | `channels/roku-ai-shell`, [docs/install-once-app.md](docs/install-once-app.md) | Written, not yet tested on a TV |
| Full-screen detail pages from JSON (`screen:` buttons) | `channels/stevenet-display`, [docs/detail-screens.md](docs/detail-screens.md) | Written, untested on TV |
| UPS (battery backup) status on the TV, no drivers | `hub/ups`, [docs/ups-on-roku.md](docs/ups-on-roku.md) | Hub side tested |
| Clickable web browser on the TV (hub runs Chromium, TV shows it) | `hub/browser`, [docs/remote-browser.md](docs/remote-browser.md) | Hub tested, TV untested |
| Install the hub yourself (Linux tested, Windows untested) | [hub/README.md](hub/README.md) | Linux tested |

Details: [docs/ecp.md](docs/ecp.md) and [docs/developer-mode.md](docs/developer-mode.md). Running log of discoveries: [docs/findings.md](docs/findings.md).

## Quick start

On the Roku, set **Settings > System > Advanced system settings > Control by mobile apps** to **Enabled** (Roku OS 14.1 and later). Then, from any computer on the same network:

```powershell
# PowerShell (Windows). Replace ROKU_IP with your Roku's address.
Invoke-RestMethod http://ROKU_IP:8060/query/device-info
Invoke-WebRequest -Method Post http://ROKU_IP:8060/keypress/Home -UseBasicParsing
```

```bash
# curl (Linux, macOS, Windows)
curl http://ROKU_IP:8060/query/device-info
curl -X POST http://ROKU_IP:8060/keypress/Home
```

## Roadmap
1. Map every ECP endpoint on several device types and Roku OS versions.
2. A small command-line tool and a Windows desktop app to control every Roku on the network.
3. A sideloaded "AI display" channel: show dashboards, reports and website previews on the TV on command.
4. Agent-friendly interface so AI assistants can drive a Roku safely (read state, launch, return to what was playing).

## Repo layout
| Path | What's in it |
|---|---|
| `docs/` | The documentation, also published as the website (GitHub Pages). |
| `docs/findings.md` | Dated log of what we tried and what happened. |
| `tools/` | Scripts and, later, the desktop app. |
| `AGENTS.md` | Rules for AI agents working in this repo (privacy, testing, changelog). |

## Contributing
Issues and pull requests are welcome, especially results from Roku models and OS versions we don't have. Please say which device, Roku OS version and settings you tested with.

## License
MIT, see [LICENSE](LICENSE).

## Changelog
Append only. Newest at the bottom. Format: date time (time zone) | agent | reference | what changed | files | result.

- 2026-12-17 15:00 (America/New_York) | claude-chat (for Steve) | AI-HQ tasks 2026-12-15-roku-exploration, 2026-12-17-roku-ai-dashboard | Created the public repo and first docs from findings already tested on a Philips Roku TV (Roku OS 16.0.4): ECP queries and keypresses, the "Control by mobile apps" requirement, developer mode. Set up GitHub Pages from `docs/`. | README.md, AGENTS.md, LICENSE, .gitignore, docs/index.md, docs/ecp.md, docs/developer-mode.md, docs/findings.md, docs/_config.yml, tools/README.md | Done. Sideloading, desktop app and dashboard not started.
- 2026-12-17 15:15 (America/New_York) | claude-chat (for Steve) | AI-HQ task 2026-12-17-roku-ai-dashboard | Added the first sideloaded channel and its build and install scripts. Installed it on a Philips Roku TV (Roku OS 16.0.4): it opened through ECP /launch/dev and reported as app id dev. | channels/hello-ai/*, tools/build-channel.ps1, tools/sideload.ps1, docs/findings.md, docs/ecp.md, docs/developer-mode.md, README.md | Worked on the first try.
- 2026-12-17 15:35 (America/New_York) | claude-chat (for Steve) | AI-HQ task 2026-12-17-roku-ai-hub | Added channels/stevenet-display v0.2.2: pulls a JSON screen from a home server, with a clock, weather, status cards and action buttons. Tested on a Philips Roku TV (Roku OS 16.0.4): the screen loads, the /input refresh works, and a button press ran an action on the server. The first build didn't compile because box/val are reserved words. | channels/stevenet-display/*, docs/findings.md, README.md | Working. The public server (roku-ai-hub) is planned next; see the AI-HQ task.
2026-12-19 00:40 (EST) | claude-stevelaptop | UPS page | Added hub/ups (UPS reader, collector, pusher), screen: detail pages in stevenet-display v0.4.0, docs/ups-on-roku.md, docs/detail-screens.md, findings entry | hub/ups/*, channels/stevenet-display/*, docs/* | hub tested on two Liebert PST5; TV page untested
2026-12-19 02:10 (EST) | claude-stevelaptop | remote browser + hub cleanup | Remote browser (hub/browser), setup page (hub/web), menus and bookmarks from config, app v0.5.0, hub moved into this repo with Linux installer and untested Windows installer | hub/*, channels/stevenet-display/*, docs/remote-browser.md | hub tested on Arch; TV side and Windows untested
2026-12-19 16:20 (EST) | claude-stevelaptop | install-once app | channels/stevenet-display split into roku-ai-shell (sideloaded once) and roku-ai-ui (component library served by the hub); hub build_lib.py, /api/tvs/restart, full config API; setup page edits TVs, buttons, menus, bookmarks, weather, sites, raw JSON | channels/*, hub/*, docs/install-once-app.md | hub tested on Arch; TV untested
