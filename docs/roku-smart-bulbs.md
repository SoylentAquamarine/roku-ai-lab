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

There is no username/password login (Roku emails a code for each new login). The
client uses the login of the my.roku.com website. Two ways to give it one:

- **From a computer or phone (easiest):** the hub's setup page > *Roku account* > *Sign in to Roku*. Roku's own page
  shows as a picture you click and type into; then press *I'm signed in*. *Forget the login* deletes it again.
- **On the TV:** Lights > *Connect the lights, step 1* opens my.roku.com in the
  TV's web browser. Sign in there yourself, press Back, then press *Step 2: I'm
  signed in*. The hub checks the login with Roku and keeps it.
- **By hand:** sign in to **my.roku.com/smarthome** in a desktop browser, copy
  the `Cookie` header of the `leaves` request from DevTools (F12, Network, filter
  `leaves`, reload), and paste it into `roku-smarthome login`.

Either way it's saved in `~/.config/roku-smarthome/cookies.json` on the hub, and
Roku refreshes it on use, so it should keep working. Treat that file like a
password. It is never shown on the TV or written to a log.

## On the hub

```
python -m pip install roku-smarthome          # into the hub's venv
roku-smarthome login                          # paste the Cookie header
roku-smarthome status                         # list devices
roku-smarthome on "bedroom"                   # names can be shortened
roku-smarthome brightness "bedroom" 30
roku-smarthome temp "bedroom" 2700
```

On the TV, the Lights page then has All on, All off, Dim (warm, 25%), Sunrise
and a tile per light or plug. A light's own page has On, Off, 100/60/30/10%, warm
white and daylight, as far as that light supports them. Code: `hub/roku_lights.py`,
`hub/actions/light*.py`. A Home Assistant webhook (`ha_webhooks`) wins if set.

Status (2026-12-23): all buttons tested against a fake Roku service. Signing in on
the TV and real bulbs: **not tested yet**.
