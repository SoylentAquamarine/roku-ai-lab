---
title: Controlling a Roku with ECP
---

# Controlling a Roku with ECP

Every Roku TV and player runs a small web service called the **External Control Protocol (ECP)** on port **8060**. It's what phone remote apps use. Anything on the same local network can talk to it with plain HTTP. There is **no password**.

Roku's official reference: [External Control Protocol](https://developer.roku.com/docs/developer-program/dev-tools/external-control-api.md).

## Required setting (Roku OS 14.1 and later)
**Settings > System > Advanced system settings > Control by mobile apps** must be **Enabled**.
- With it **Limited**, queries may work but button presses come back as **HTTP 403 Forbidden**.
- **Permissive** isn't needed for anything below.

*Tested: Philips 60" Roku TV, model 60PQL7656/F7, Roku OS 16.0.4.*

## Reading information (GET)
| Request | Returns | Status |
|---|---|---|
| `GET /query/device-info` | Model, Roku OS version, power state, network type, and more (XML) | Tested |
| `GET /query/apps` | Installed channels with their IDs (XML) | Tested |
| `GET /query/active-app` | The channel on screen now. A sideloaded channel shows id `dev`. | Tested |
| `GET /query/media-player` | Playback state | Untested |
| `GET /query/tv-channels`, `/query/tv-active-channel` | Antenna channels (TVs only) | Untested |

## Doing things (POST)
| Request | Effect | Status |
|---|---|---|
| `POST /keypress/Home` | Press Home | Tested |
| `POST /keypress/PowerOff`, `/keypress/PowerOn` | Turn a Roku TV off or on | Tested |
| `POST /keypress/<key>` | Other buttons: `Up`, `Down`, `Left`, `Right`, `Select`, `Back`, `Play`, `VolumeUp`, `VolumeDown`, `VolumeMute`, ... | Untested |
| `POST /launch/<app-id>` | Open a channel (ID from `/query/apps`) | Untested for store channels |
| `POST /launch/dev` | Open the sideloaded channel | Tested |
| `POST /keypress/Lit_<char>` | Type one character into a text box | Untested |
| `GET /query/apps` | On a Roku TV, also lists the inputs (ids like `tvinput.hdmi1`, `tvinput.dtv`) | Tested |
| `POST /launch/tvinput.hdmi1` | Switch the TV to an input (here HDMI 1) | Tested |
| `POST /input?key=value` | Send values to the running app (it gets a roInputEvent) | Tested |

**What ECP can't do:** it doesn't expose picture or sound settings (picture mode,
game mode, motion smoothing and the like). `/query/device-info` only reports
basics such as model, software version and power state. Those settings have to be
read and changed on the TV itself.

## Finding your Rokus
Each Roku answers on port 8060, so the simplest discovery is to check which addresses on your network answer `GET http://<address>:8060/query/device-info`. Roku also supports SSDP discovery (untested here).

Note: a TV-brand Roku (Philips, Hisense, TCL, ...) often uses a Wi-Fi chip from another maker, so its MAC address won't look like a Roku. Ask each device for `/query/device-info` instead of going by MAC vendor.

## Example (PowerShell)
```powershell
$roku = 'http://ROKU_IP:8060'
[xml]$info = (Invoke-WebRequest "$roku/query/device-info" -UseBasicParsing).Content
$info.'device-info' | Select-Object model-name, software-version, power-mode
Invoke-WebRequest -Method Post "$roku/keypress/Home" -UseBasicParsing | Out-Null
```
