# A clickable web browser on a Roku TV

Roku TVs have no web engine, and there's no browser app worth using. So the hub runs one for the TV.

**Status:** hub side tested 2026-12-19 on Arch Linux (headless Chromium via Playwright: opening Wikipedia,
scrolling and taking 1280x720 screenshots, about 1 s per action). The TV side (cursor, menu, keyboard) is in app
v0.5.0, **not yet tested on a TV**.

## How it works

```
TV remote ──> Roku app ──POST /api/browser/click {x,y}──> hub ──> headless Chromium
TV screen <── Poster <──── GET /browser/frame.jpg?v=N ───── hub <── screenshot after each action
```

- `hub/browser/browser_service.py` keeps one Chromium page open (1280x720) and takes a JPEG screenshot after every
  click, scroll or keypress, and every few seconds while the TV is watching, so live pages keep moving.
- The TV app draws the screenshot full screen and a cursor on top. It converts the cursor from 1920x1080 screen
  pixels to page pixels before sending a click.
- Two Posters take turns: the next screenshot loads into the hidden one and they swap when it's ready, so the
  picture never flashes black.
- Chromium closes after 10 idle minutes to give the memory back (about 300 MB).

## Remote controls

| Button | Does |
|---|---|
| Arrows | move the cursor (hold to speed up; push past the top or bottom edge to scroll) |
| OK | click |
| << / >> | scroll up / down |
| Instant Replay | back a page |
| * (or Play) | menu: type text, open an address or search, bookmarks, back, reload, leave |
| Back | leave the browser |

**Typing:** Roku TVs don't support USB or Bluetooth keyboards (Roku's own forums confirm it). The menu opens
Roku's on-screen keyboard, and the hub's setup page (`http://HUB:8090/setup/`) works as a phone keyboard: it shows
the TV browser, you tap on the picture to click, and type into a box.

## Bookmarks

Set them on the setup page (or `bookmarks` in config.json). They show in the browser's * menu.

## Gotchas

- Playwright's sync API isn't thread-safe, so the browser is its own single-threaded service; the main hub server
  (which is multi-threaded) passes `/api/browser/*` through to it.
- `--no-sandbox` is used because the service runs as a normal user without Chromium's sandbox setup. Only use it
  on a trusted home network.
