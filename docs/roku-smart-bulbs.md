# Roku Smart Home bulbs and plugs from the hub

Roku TVs and Roku Smart Home devices (bulbs, plugs, cameras) are separate
systems. Home Assistant's Roku integration only covers TVs and streamers. There
is no official API for the smart home devices.

## What works (as of December 2026)

The unofficial **roku-smarthome** client (MIT, `pip install roku-smarthome`,
https://github.com/addition-official/roku-smarthome) talks to the same cloud
service as the my.roku.com website.

- Tested by its author: Smart Plug SE and the white Smart Bulb: status, on/off,
  brightness, color temperature.
- Implemented but untested: RGB color bulbs.
- Cameras show up in the device list, but there is no video.
- It goes through Roku's cloud, not the bulbs' IP addresses, so it needs internet.

## How sign-in works

There is no username/password login (Roku emails a code for each new login).
You sign in to **my.roku.com/smarthome** in a desktop browser yourself, copy the
`Cookie` header of the `leaves` request from DevTools (F12, Network, filter
`leaves`, reload), and paste it into `roku-smarthome login`. The client checks it
and saves it to `~/.config/roku-smarthome/cookies.json`. Roku refreshes the
cookie on use, so it should keep working. Treat that file like a password.

## On the hub

```
python -m pip install roku-smarthome          # into the hub's venv
roku-smarthome login                          # paste the Cookie header
roku-smarthome status                         # list devices
roku-smarthome on "bedroom"                   # names can be shortened
roku-smarthome brightness "bedroom" 30
roku-smarthome temp "bedroom" 2700
```

Hub actions (`hub/actions/lights-*.py`, `go-to-bed.py`) can call these commands.

Status: client installed on the author's hub; sign-in and real bulb control
**not tested yet**.
