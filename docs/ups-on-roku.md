# Battery backup (UPS) status on a Roku TV

Built 2026-12-18/19 in one evening, by talking to an AI agent (Claude) that wrote and deployed the code.
Source: [hub/ups](../hub/ups). Page format: [detail-screens.md](detail-screens.md).

## What it shows

One panel per UPS: status (on mains / on battery / needs attention), charge and warning level, runtime left,
load, input and output voltage and frequency, battery voltage, the voltages where it switches to battery,
voltage correction, faults, replace-battery flag, beeper setting, model and serial. Under that: outages,
minutes on battery and USB dropouts over the last 24 hours and 7 days. The footer lists recent events
(power out, power back, UPS unplugged, battery low).

## How it fits together

```
UPS --USB--> hub (Linux)  --ups_collect.py every minute--> history + www/roku/ups.json --> Roku app
UPS --USB--> other box  --ups_push.py every minute--> POST hub/api/ups/<name> --^
```

## What we learned

**Tested** (hub side, 2026-12-19, two Vertiv Liebert PST5):

- **No driver needed.** A USB UPS is a HID "power device". Linux exposes it as `/dev/hidraw*`. Parsing its HID
  report descriptor (usage pages 0x84 Power Device and 0x85 Battery System) and asking for each feature report
  with the `HIDIOCGFEATURE` ioctl gets every value. About 200 lines of plain Python, so it also runs on
  Batocera, where you can't install NUT.
- **Scaling is vendor-specific.** The Liebert reports voltages and frequencies in hundredths (12180 = 121.8 V,
  6020 = 60.2 Hz), battery voltage in hundredths (1380 = 13.8 V), and nominal and transfer voltages in units of
  10^-7 (910000000 = 91 V). The descriptor's unit exponent didn't say so.
- **Runtime depends on load.** Same model: 62 min at 0-11% load, 16 min at 32% load.
- **A flaky USB link looks like this:** the UPS vanishes and reappears every ~20 s, and the kernel log fills with
  `error -71` / `device not accepting address`. A new cable didn't fix it; moving to a different USB port did.
  The app counts this as "dropouts" (the device number in sysfs changes on every reconnect).
- **Keep the second machine awake.** On the Batocera box we turned off Wi-Fi power saving and USB autosuspend,
  or readings stop.

**Gotchas while vibe coding it from Windows:**

- Sending shell commands from Windows PowerShell through `ssh` mangles quotes and backslashes. `sed "s/\r$//"`
  arrived as `s/r$//` and silently deleted every `r` at the end of a line, breaking the Python. Fix: convert
  files to LF on Windows before `scp`, and send multi-line work as a script file.
- On the hub, udev stopped responding (likely flooded by the bad USB port), so a udev permission rule never
  applied. We ran the collector as root instead.

**Untested:** the UPS page on the TV itself (needs the next sideload), and UPS brands other than Liebert.
