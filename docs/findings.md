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
- The remote sequence (Home ×3, Up ×2, Right, Left, Right, Left, Right) opened the developer settings. After setting a password, the developer web server answered on port 80 and asked for the `rokudev` login.

**2026-12-15 | home network | Finding Rokus**
- A network scan found 8 devices with Roku-made MAC addresses. The Philips TV wasn't one of them: its Wi-Fi chip is from another maker. Lesson: identify Rokus by asking `:8060/query/device-info`, not by MAC vendor.

**2026-12-17 | Philips 60" Roku TV (60PQL7656/F7), Roku OS 16.0.4 | First sideloaded channel (channels/hello-ai)**
- Built the zip with `tools/build-channel.ps1` (forward-slash paths, manifest at the root) and installed it with `tools/sideload.ps1`: a digest-authenticated POST to `http://ROKU_IP/plugin_install` as `rokudev`, run by the owner, who typed the password.
- The channel installed as `roku-ai-lab Hello` v0.1.1. `POST :8060/launch/dev` opened it, and `GET :8060/query/active-app` then reported it with app id `dev`. `GET :8060/query/apps` also lists it under id `dev`.
- From the home screen to the app running: about 10 seconds.
