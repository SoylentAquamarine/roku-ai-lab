# Detail screens: a full-screen page from one JSON file

The display app (`channels/stevenet-display`) can open a full-screen detail page from a button.
The first one is the UPS page ([ups-on-roku.md](ups-on-roku.md)), but nothing in the app is UPS-specific:
any script that writes the JSON below gets a page on the TV.

**Status:** code written 2026-12-19, **untested on a TV** until the next sideload.

## How it works

1. The home server's screen JSON lists a button whose id starts with `screen:`:
   ```json
   { "id": "screen:ups", "label": "UPS" }
   ```
2. Pressing it makes the app fetch `<server>/roku/ups.json` and draw it full screen.
3. The page reloads every 30 s by itself. **Back** returns to the dashboard.

## The JSON

```json
{
  "title": "UPS",
  "subtitle": "Readings every minute since Dec 19 00:11",
  "updated": "2026-12-19 00:30:00",
  "columns": [
    { "heading": "UPS on the hub", "state": "ok",
      "lines": ["Status: On mains, fully charged", "Battery: 100%", "Runtime left: 62 min"] },
    { "heading": "UPS on second machine", "state": "warn",
      "lines": ["Status: On mains, charging", "Battery: 85%"] }
  ],
  "footer": "Recent events: ..."
}
```

- `columns`: 1 to 3 panels side by side. `state` (`ok`, `warn`, `bad`) colors the bar on top of the panel green, amber or red.
- `lines`: plain text, one per line. Long lines wrap. About 20 lines fit per panel at 1080p.
- Everything else is optional.

## Notes for vibe coders

- Keep the TV app dumb and the server smart: the app only draws what the JSON says. Adding a new page means
  writing a new JSON file on the server, with no app change and no sideload.
- Write the JSON to a temp file and rename it into place, so the TV never reads a half-written file.
- BrightScript gotcha: some common words are built-in function names (`box`, `val`), so they can't be variable
  names. We also avoid `line` to be safe.
