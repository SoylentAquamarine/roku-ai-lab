# UPS monitoring on a Roku TV

Shows everything your battery backups (UPS) report on the TV: charge, runtime left, load, input and output
voltage, battery voltage, transfer points, warnings, plus 24-hour and 7-day history (outages, minutes on
battery, USB dropouts). Readings are taken every minute and kept for 30 days.

Full write-up and lessons learned: [docs/ups-on-roku.md](../../docs/ups-on-roku.md).

## Files

| File | Runs on | What it does |
|---|---|---|
| `ups_read.py` | any Linux box with a UPS plugged in by USB | Reads every value the UPS reports, straight from `/dev/hidraw*`. No NUT, no drivers, plain Python 3. Prints JSON. |
| `ups_collect.py` | the hub (the Linux box that feeds the TV) | Every minute: reads the local UPS, picks up readings other machines sent in, logs history and events, writes the TV screen `www/roku/ups.json`. |
| `ups_push.py` | any other machine with a UPS | Every minute: reads its UPS and POSTs it to the hub at `/api/ups/<name>`. |

The hub's web server needs one small endpoint, `POST /api/ups/<name>`, that saves the body to
`state/ups/remote-<name>.json`. The TV app needs a button with id `screen:ups` (see
[docs/detail-screens.md](../../docs/detail-screens.md)).

## Try it

```bash
sudo python3 ups_read.py          # what does my UPS report?
sudo python3 ups_read.py --raw    # include unnamed vendor values too
```

Run `ups_collect.py` from a systemd timer every 60 s (as root, or give your user access to the UPS's
hidraw device). Files live under `HUB_BASE` (default `/srv/roku-ai-hub`). `hub/linux/install.sh` sets all of this up.

**Tested:** two Vertiv Liebert PST5 UPSes, one on Arch Linux (kernel 7.0) and one on Batocera (kernel 6.18).
Other HID power devices (APC, CyberPower, Eaton) use the same USB standard and should work, but are **untested**.
