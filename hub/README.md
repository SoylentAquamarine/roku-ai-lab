# roku-ai-hub

The home server behind the **Roku AI Hub** TV app. The app (`channels/roku-ai-shell`) is installed once and only
knows the hub's address; it downloads its screens (`channels/roku-ai-ui`) from the hub, so TVs never need another
sideload. See [docs/install-once-app.md](../docs/install-once-app.md).

| Feature | Files | Status |
|---|---|---|
| Install-once TV app that loads its screens from the hub | `channels/roku-ai-shell`, `build_lib.py` | Written 2026-12-19, not yet tested on a TV |
| Setup page: TVs, buttons, menu pages, bookmarks, weather, websites, raw JSON | `web/setup/` | Tested in a browser |
| Home screen, menus, status cards, buttons | `hub_server.py`, `update_status.py`, `actions/` | Tested (Arch Linux, Roku OS 16) |
| Setup page in any browser (bookmarks, browser home page, type into the TV browser) | `web/setup/` â†’ `http://HUB:8090/setup/` | Written 2026-12-19, testing |
| Remote web browser on the TV (cursor, click, scroll, type) | `browser/browser_service.py` | Written 2026-12-19, testing |
| UPS (battery backup) page, no drivers | `ups/` ([README](ups/README.md)) | Tested, Linux only |
| Website screenshot previews | `preview.py` (needs Firefox + ImageMagick) | Tested on Linux |
| **Windows install** | `windows/install.ps1` | **Untested** |

## Install on Linux (tested on Arch)

```bash
git clone https://github.com/SoylentAquamarine/roku-ai-lab
cd roku-ai-lab
sudo bash hub/linux/install.sh          # add NO_BROWSER=1 to skip the remote browser
```

Then open `http://HUB_IP:8090/setup/` from any computer or phone on your network, and edit
`/srv/roku-ai-hub/config.json` for the rest (see `config.example.json`).

## Install on Windows (untested)

Install Python 3.9+ from python.org, then in PowerShell **as Administrator**:

```powershell
git clone https://github.com/SoylentAquamarine/roku-ai-lab
cd roku-ai-lab
powershell -ExecutionPolicy Bypass -File hub\windows\install.ps1
```

It installs to `C:\roku-ai-hub` and runs as Windows scheduled tasks. UPS monitoring isn't available on Windows yet.
If you try it, please tell us what happened.

## Put the app on a TV (once)

Turn on developer mode on the TV ([docs/developer-mode.md](../docs/developer-mode.md)), then from Windows:

```powershell
.\tools\build-channel.ps1 -Channel channels\roku-ai-shell
.\tools\sideload.ps1 -Roku ROKU_IP -Zip build\roku-ai-shell.zip
```

The app asks for the hub's address (like `192.168.1.50:8090`). After that, everything is set on the setup page,
`http://HUB_IP:8090/setup/`: TVs, home buttons, menu pages, bookmarks, weather, websites.
## Button ids (config.json `buttons` and `menus`)

| id | What the TV does |
|---|---|
| `day-mode`, `night-mode`, any name | runs `actions/<name>.py` (or an executable `actions/<name>`) on the hub |
| `menu:<name>` | opens the page `menus.<name>` (its own cards and buttons); Back returns |
| `screen:<name>` | full-screen detail page from `www/roku/<name>.json` ([docs/detail-screens.md](../docs/detail-screens.md)) |
| `preview:<site>` | screenshot viewer for a site listed in `sites` |
| `browser:` or `browser:<url>` | the remote web browser |
| `setup:` | the app's hub-address screen |

## Remote browser controls on the TV

Arrows move the cursor (hold to speed up; push past the top or bottom edge to scroll). **OK** clicks.
**<<** / **>>** scroll. **Instant Replay** goes back a page. **\*** opens the menu: type text, open an address or
search, bookmarks, reload, leave. **Back** leaves the browser. Roku TVs can't use a USB or Bluetooth keyboard, so
for longer typing use the setup page on your phone: it shows the TV browser, you can tap on it, and type.

## Safety

No login: run the hub only on your own home network and never forward its ports to the internet. The remote
browser can open any web address, and its sign-ins stay in its own Chromium profile on the hub.

## Troubleshooting

- Turn on **Debug logging** on the setup page (or `"debug": true` in config.json). Every TV then reports each
  button, key and browser step to the hub. Read it at `http://HUB:8090/api/tvlog/view` or with the **TV debug log**
  button on the TV's Help page. The app always reports how its screens loaded.
- The TV's own console (compile errors, crashes): `telnet ROKU_IP 8085`.
- Hub logs: `journalctl -u roku-hub -u roku-browser -f` (Linux).

## Help on the TV

A **Help** button (`menu:help`) works even if config.json doesn't define that page: the hub makes one with
"Using the remote" plus buttons that open the setup page and the TV debug log right on the TV, in the web browser.
Define `menus.help` in config.json to replace it.

## Lights

`actions/lights-on`, `lights-off`, `lights-dim`, `lights-sunrise` and `go-to-bed` send Home Assistant
webhooks named in config.json `ha_webhooks`. In Home Assistant, make an automation with a **Webhook** trigger
for each, then paste its URL into `ha_webhooks`. Without a webhook, the light buttons control Roku Smart Home bulbs directly
(see docs/roku-smart-bulbs.md).

## Diagrams

Put a [Mermaid](https://mermaid.js.org/) diagram in `<HUB_BASE>/diagrams/<name>.mmd` and the hub serves it as a
full-screen page at `/diagrams/<name>.html`. Show it on the TV with a button whose id is
`browser:http://HUB_IP:8090/diagrams/<name>.html`: the hub's browser draws it, so you can scroll and zoom around with
the remote. It also works in any browser on your network. (The page loads Mermaid from the jsDelivr CDN, so the hub
needs internet access.)
## Swap game controllers (Batocera)

Button id `swap-controllers` swaps player 1 and player 2 on a Batocera game box over SSH and restarts its menu; it
refuses while a game is running. Needs `"batocera": {"host": "root@batocera.local"}`, an SSH key, and
`batocera/swap-controllers` copied to the box. Full steps: [docs/batocera-controllers.md](../docs/batocera-controllers.md).
## Local AI (Ollama)

When the hub can reach Ollama, a **Local AI** page appears (button id `menu:ai`): models installed and loaded on each machine (`screen:ai`), **Unload all models** (frees memory), **Restart Ollama** (the hub's own, Linux), and **Load <model>** if `ai_default_model` is set. Several AI machines: `"ai_machines": [{"name": "GPU box", "url": "http://192.168.1.60:11434"}]` (Ollama must listen on the network there: `OLLAMA_HOST=0.0.0.0`). Code: `hub/ollama.py`, `actions/ai-*.py`.
