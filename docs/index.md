---
title: Roku AI Hub
---

# Turn your Roku TV into a home control screen

**Roku AI Hub** puts a dashboard on your Roku TV: the time, the weather, buttons for your lights, the health of
your computers and battery backups, and even a web browser you can click around in with the TV remote.

It's free, it runs on your own home network, and you can set it up yourself.

> Not made by Roku. "Roku" is a trademark of Roku, Inc. Only use this on TVs you own.

[![Barnyard Doom on a Roku](images/games/doom-farmer.jpg)](doom.html)

## How does it work?

Think of it like a restaurant.

- **The TV is the dining room.** It shows you things and takes your order (button presses on the remote).
- **A computer in your house is the kitchen.** We call it the **hub**. It does all the real work: it checks the
  weather, watches your battery backups, opens web pages, and decides what the TV should show.
- **The Roku AI Hub app is the waiter.** It runs on the TV, carries your button presses to the hub, and brings
  back what to show.

The cool trick: the app on the TV is tiny and you install it **once**. Every time it opens, it asks the hub for the
newest screens. So when we add a new feature, only the hub (the kitchen) changes. You never have to reinstall the
TV app.

## What can it do?

| Feature | What you see |
|---|---|
| Home screen | A big clock, the date, the weather, and your buttons |
| Menu pages | Buttons that open more buttons, like a "Home network" page |
| Status cards | Green, yellow or red boxes: websites up, computer running, disk space, battery backups |
| Battery backup (UPS) page | How full each backup battery is, how long it would last, and power outages |
| Web browser | A real web page on the TV. Move a pointer with the arrows and press OK to click |
| [Games](games.md) | 22 barnyard games for the TV remote, some for several TVs and phones at once |
| [Barnyard Doom](doom.md) | The real Doom engine, free levels, and a cow with a corn-cob gun |
| Day and night mode | Bright colors by day, dim red at night |
| Swap controllers | If you have a Batocera game box, one button picks which controller is player 1, so you don't have to get up and unplug one |
| Setup page | A web page on your phone or computer where you change all of the above |

Some parts are brand new and still being tested. The [README](https://github.com/SoylentAquamarine/roku-ai-lab#readme)
says exactly what's tested.

## What you need

1. **A Roku TV or Roku player.** Tested on a Philips Roku TV with Roku OS 16.
2. **A computer that stays on**, on the same home network, to be the hub. An old laptop is perfect.
   - **Linux:** tested (Arch Linux).
   - **Windows 10 or 11:** there's an installer, but nobody has tested it yet.
3. About 30 minutes.

## Setting it up, step by step

### 1. Get the files

On the hub computer, download the project. If you have Git:

```bash
git clone https://github.com/SoylentAquamarine/roku-ai-lab
cd roku-ai-lab
```

No Git? On the [project page](https://github.com/SoylentAquamarine/roku-ai-lab), click the green **Code** button,
then **Download ZIP**, and unzip it.

### 2. Install the hub

**Linux:** open a terminal in the `roku-ai-lab` folder and type:

```bash
sudo bash hub/linux/install.sh
```

**Windows (untested):** install Python from [python.org](https://www.python.org/downloads/) (tick "Add python.exe
to PATH"). Then right-click PowerShell, choose **Run as administrator**, go to the `roku-ai-lab` folder and type:

```powershell
powershell -ExecutionPolicy Bypass -File hub\windows\install.ps1
```

When it finishes, it tells you the hub's address, something like `192.168.1.50:8090`. **Write it down.**

### 3. Put the TV in developer mode

This lets you install your own app. With the TV's remote (the real one, not a phone app), press:

**Home** three times, **Up** two times, then **Right, Left, Right, Left, Right**.

A developer screen appears. Accept, choose a password (remember it!), and let the TV restart.
More detail: [Developer mode](developer-mode.md).

### 4. Install the TV app (one time only)

On a Windows computer in the `roku-ai-lab` folder, in PowerShell:

```powershell
.\tools\build-channel.ps1 -Channel channels\roku-ai-shell
.\tools\sideload.ps1 -Roku TV_ADDRESS -Zip build\roku-ai-shell.zip
```

Replace `TV_ADDRESS` with your TV's address (on the TV: **Settings > Network > About**). It asks for the developer
password from step 3.

**No Windows?** Make the zip on Linux or a Mac with
`cd channels/roku-ai-shell && zip -r ../../roku-ai-shell.zip .`, then open `http://TV_ADDRESS` in a web browser,
sign in as `rokudev` with your developer password, choose **Upload**, pick the zip, and press **Install**.

### 5. Tell the TV where the hub is

The app opens and says **"Point this TV at your hub."** Choose **Enter hub address** and type the address from
step 2, like `192.168.1.50:8090`. The app checks that the hub answers, saves it, and shows your home screen.

### 6. Make it yours

On your phone or computer, open `http://HUB_ADDRESS/setup/` (for example `http://192.168.1.50:8090/setup/`).
There you can:

- add your TVs,
- choose the buttons on the home screen,
- make menu pages,
- add web browser bookmarks,
- set your town for the weather.

Press **Save changes**, and the TV updates within a minute.

## Using it

| On the remote | What happens |
|---|---|
| Up / Down, OK | Pick a button |
| Back | Go back a page (on the home screen, it closes the app) |
| * (star) on the home screen | The app's own menu: reload, or change the hub address |

**In the web browser:** the arrows move a pointer (hold them to go faster), **OK** clicks, **<<** and **>>**
scroll, **Instant Replay** goes back a page, **\*** opens the menu (bookmarks, typing, web address), and **Back**
leaves the browser.

**Typing:** Roku TVs can't use a keyboard. Use the on-screen keyboard from the **\*** menu, or type on your phone:
the setup page has a "TV browser remote" box that types straight into the TV.

## Make your own copy

Want to change it? Click **Fork** on the [project page](https://github.com/SoylentAquamarine/roku-ai-lab) to get
your own copy on GitHub, change what you like, and install from your copy the same way. The TV screens live in
`channels/roku-ai-ui`; after changing them, run the hub installer again and press **Restart the app on the TVs** on
the setup page.

## More to read

- [Games](games.md): every game, its buttons, and how to add your own.
- [Barnyard Doom](doom.md): how Doom got onto a Roku TV.
- [What this project is built on](building-blocks.md): every tool and Roku feature we use, with links.
- [One app, installed once](install-once-app.md): how the TV app gets its screens from the hub.
- [A clickable web browser on a Roku](remote-browser.md)
- [Battery backup (UPS) status on a Roku](ups-on-roku.md)
- [Detail screens](detail-screens.md): make your own full-screen page with one file.
- [Roku Smart Home bulbs](roku-smart-bulbs.md): controlling Roku bulbs and plugs from the hub (not tested yet).
- [Controlling a Roku with ECP](ecp.md): how computers talk to a Roku over the network.
- [Developer mode](developer-mode.md)
- [Findings log](findings.md): every experiment, including what didn't work.

Questions, ideas or test results from your TV are welcome:
[open an issue](https://github.com/SoylentAquamarine/roku-ai-lab/issues).
