# One app, installed once: the Roku AI Hub app

**Goal:** sideload one small app on each TV, one time, and never touch it again. Everything that changes (screens,
buttons, menus, bookmarks, new features) changes on the hub computer.

**Status (2026-12-19):** written, passes the BrighterScript checker, hub side tested on Arch Linux. **Not yet tested
on a TV.**

## The design we picked

```
channels/roku-ai-shell   the app you sideload (small, never changes)
                         - first run: asks for the hub's address and port, checks it, saves it on the TV
                         - then downloads the screens from http://HUB:8090/roku/lib.zip and runs them
                         - if the hub can't be reached: a page with "Try again" and "Change hub address"
                         - * on the home screen: its own menu (reload, change hub address)
channels/roku-ai-ui      the screens (home, menus, detail pages, previews, web browser)
                         - never sideloaded: the hub packages it as a Roku "component library" (build_lib.py)
hub/                     serves the screens, the JSON they show, and the setup page in a web browser
```

Roku's `ComponentLibrary` node downloads SceneGraph components at run time. Roku's docs say a **sideloaded** app may
load an unsigned library over plain HTTP; a Channel Store app would need HTTPS or a signed library. Components in the
library are created as `RokuAiUi:HubMain`, and the library's own files are addressed with `libpkg:/`.

Updating the TVs: edit `channels/roku-ai-ui`, re-run the installer (or `build_lib.py`), then press **Restart the app
on the TVs** on the setup page. The hub sends Home and `launch/dev` over ECP; on start the app sees a new library
version and downloads it. (A library loads once per app run, so a restart is needed for new code. Changes to buttons,
menus and bookmarks don't need even that: they're JSON and show up within a minute.)

## Other designs we weighed

| Idea | Why not (for now) |
|---|---|
| Keep adding screen types to the sideloaded app, driven by JSON | Every new kind of screen means a new sideload. That's what we had. |
| A generic "draw these rectangles and labels" renderer in the app | Very flexible, but we'd be inventing a UI language, and anything it can't express still needs a sideload. |
| Render everything as web pages on the hub and stream pictures (like the remote browser) | One codebase for TV, phone and laptop, but ~1 s per key press and no smooth focus or animation. We kept this for the web browser only. |
| **Component library from the hub** | Native Roku speed and widgets, and new code arrives without a sideload. Only the address screen lives in the app. |

## First-time setup, start to finish

1. Install the hub: `sudo bash hub/linux/install.sh` (Windows: `hub\windows\install.ps1`, untested). It prints
   the hub's address.
2. Put the TV in developer mode and sideload `build/roku-ai-shell.zip` (`tools/sideload.ps1`).
3. The app opens on "Point this TV at your hub". Choose **Enter hub address** and type e.g. `192.168.1.50:8090`.
   It checks `/api/health` before saving.
4. Open `http://HUB:8090/setup/` on a phone or computer: add the TV (with its Roku address so the hub can restart
   it), set the home buttons, menu pages, bookmarks, weather and websites.

The hub can also set a TV's address without typing on the remote:
`POST http://ROKU_IP:8060/launch/dev?server=http://HUB_IP:8090&screen=living-room`.
