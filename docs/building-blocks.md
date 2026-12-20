---
title: What this project is built on
---

# What this project is built on

Roku AI Hub is glued together from public tools and documented Roku features.
This page lists each one, what we use it for, and where to read more. Nothing
here needs a paid account.

## Roku features

| Piece | What we use it for | Learn more |
|---|---|---|
| **External Control Protocol (ECP)**, port 8060 | The hub talks to the TVs over the home network: read device info, press buttons, switch inputs, open and restart our app, send it settings. No password; the TV needs *Control by mobile apps* set to Enabled. | [Our ECP page](ecp.md) · [Roku's reference](https://developer.roku.com/docs/developer-program/dev-tools/external-control-api.md) |
| **Developer mode and sideloading** | Installing our own app on the TV once, from a zip. | [Our page](developer-mode.md) · [Roku developer setup](https://developer.roku.com/docs/developer-program/getting-started/developer-setup.md) |
| **SceneGraph and BrightScript** | The language and screen system Roku apps are written in. | [SceneGraph overview](https://developer.roku.com/docs/developer-program/core-concepts/core-concepts.md) |
| **ComponentLibrary** | The trick behind the install-once app: the TV downloads its screens from the hub each time the app starts, so updates never need a reinstall. | [Our page](install-once-app.md) · [Roku reference](https://developer.roku.com/docs/references/scenegraph/control-nodes/componentlibrary.md) |

## Tools on the hub computer

| Piece | What we use it for | Learn more |
|---|---|---|
| **Python 3** (no web framework) | The hub web server, setup page, actions and status updates. | [python.org](https://www.python.org/) |
| **Playwright + Chromium** | The TV's web browser: Chromium runs on the hub and the TV shows pictures of the page. | [Our page](remote-browser.md) · [Playwright for Python](https://playwright.dev/python/) |
| **Mermaid** | Network diagrams drawn from a short text file and shown on the TV. Loaded from the jsDelivr CDN. | [mermaid.js.org](https://mermaid.js.org/) |
| **Ollama** | The *Local AI* page: shows which AI models are loaded on your computers and can load or unload them. | [Ollama API](https://github.com/ollama/ollama/blob/main/docs/api.md) |
| **Open-Meteo** | Weather on the home screen. Free, no key. | [open-meteo.com](https://open-meteo.com/) |
| **USB HID Power Device class** | Reading battery backups (UPS) straight from USB, no driver software. | [Our page](ups-on-roku.md) · [USB-IF spec](https://www.usb.org/document-library/power-device-class-document-10) |
| **BrighterScript** | Checks the TV code for mistakes before it goes on a TV (developer tool only). | [rokucommunity/brighterscript](https://github.com/rokucommunity/brighterscript) |

## Smart home (optional)

| Piece | What we use it for | Learn more |
|---|---|---|
| **Home Assistant webhooks** | The Lights buttons and routines (Go to bed, Sunrise...) can call a Home Assistant automation. | [Webhook trigger](https://www.home-assistant.io/docs/automation/trigger/#webhook-trigger) |
| **roku-smarthome** (unofficial) | Roku Smart Home bulbs and plugs, through the same cloud service as my.roku.com. **Not tested here yet.** | [Our page](roku-smart-bulbs.md) · [GitHub](https://github.com/addition-official/roku-smarthome) |

## How it fits together

1. The **hub** (a Linux or Windows computer at home) gathers information and
   serves the TV screens.
2. The **TV app**, installed once, downloads its screens from the hub.
3. The hub uses **ECP** to wake, restart and steer the TVs.
4. Everything you change happens on the hub, through its setup page in any web browser.

See the [findings log](findings.md) for every test, including what didn't work.
