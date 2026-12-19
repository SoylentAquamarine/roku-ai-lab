---
title: Roku developer mode
---

# Roku developer mode

Developer mode lets you install ("sideload") your own channel onto a Roku, without publishing it in the Roku Channel Store. It's how we'll put custom displays on the TV.

Roku's official guide: [Developer environment setup](https://developer.roku.com/docs/developer-program/getting-started/developer-setup.md).

## Turning it on
1. On the **physical remote**, press: **Home** 3 times, **Up** 2 times, then **Right, Left, Right, Left, Right**.
2. A developer settings screen appears. Accept the agreement, then set a password for the developer web server. Keep that password out of any repo.
3. The Roku restarts.

*Tested: Philips 60" Roku TV, Roku OS 16.0.4.*

## What it gives you
- A **developer web server** on port **80** of the Roku (`http://ROKU_IP/`), signed in as user **`rokudev`** with the password you set. It's used to upload a channel as a .zip. *Tested: the server answers and asks for the password.*
- Only **one** sideloaded channel at a time; uploading a new one replaces it. *(From Roku's docs; untested here.)*

## Installing a channel
Tested 2026-12-17 (Philips Roku TV, Roku OS 16.0.4) with `channels/hello-ai`:
```powershell
.\tools\build-channel.ps1 -Channel channels\hello-ai                 # makes build\hello-ai.zip
.\tools\sideload.ps1 -Roku ROKU_IP -Zip build\hello-ai.zip            # asks for the developer password
```
`sideload.ps1` posts the zip to `http://ROKU_IP/plugin_install` (digest sign-in as `rokudev`), then opens it with ECP `POST :8060/launch/dev`. Installing a new zip replaces the old sideloaded channel.

For the Roku AI Hub app, use `channels\roku-ai-shell` (build zip `build\roku-ai-shell.zip`). It's the only app a TV
needs; its screens come from the hub. See [the website's setup steps](index.md).

## Not tried yet
- Whether the sideloaded channel survives a restart.
- Removing it from a script, and taking screenshots of it (the developer server has pages for both).