---
title: roku-ai-lab
---

# roku-ai-lab

Practical, tested notes on controlling Roku TVs and players from scripts, a desktop app and AI assistants.

Roku devices can be controlled over your home network, but there isn't much hands-on writing about doing it from your own tools. This site records what we try on real devices, including what doesn't work.

> Not affiliated with Roku, Inc. Only control devices you own.

## Start here
- [Controlling a Roku with ECP](ecp.md): read device info and press remote buttons with simple web requests. Start here.
- [Developer mode](developer-mode.md): turn it on so you can install your own channel.
- [Battery backup (UPS) status on a Roku](ups-on-roku.md): read a USB UPS with no drivers and show it on the TV.
- [Detail screens](detail-screens.md): give the TV a full-screen page by writing one JSON file.
- [One app, installed once](install-once-app.md): the TV app loads its screens from your hub, so it never needs updating.
- [A clickable web browser on a Roku](remote-browser.md): the hub runs Chromium, the TV shows it, the remote clicks.
- [Install the hub](https://github.com/SoylentAquamarine/roku-ai-lab/tree/main/hub): Linux (tested) and Windows (untested).
- [Findings log](findings.md): every experiment so far, with results.

## Status
- **Working:** reading device info and installed channels, Home and power buttons, developer mode.
- **Next:** the rest of the ECP commands, launching channels, sideloading a first custom channel.
- **Planned:** a Windows desktop app to control every Roku in the house, and a TV channel that shows AI-made dashboards and previews on command.

Source and contributions: [github.com/SoylentAquamarine/roku-ai-lab](https://github.com/SoylentAquamarine/roku-ai-lab)
