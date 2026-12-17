# Instructions for agents

These notes explain how the status pages work so a Claude agent (or any other automation) can keep them current.
I created the project for personal use; follow these steps when I ask you to update or reuse it.

## How it works

```
data.json + config.json --> build.py + templates/page.html --> dist/index.html (Today + All items views)
```

- `templates/page.html` contains all styles and script for both views. `build.py` replaces the
  `@@...@@` placeholders: the data and config go into `<script type="application/json">` blocks, the photo
  (if present) is embedded as a data URI, so the output page is one standalone file.
- Everything on the page is drawn in the browser from that JSON: tiles, tabs, cards, filters and the dates.
  "Today", "overdue" and "next work day" are worked out from the viewer's clock, not from `asOf`.
- The page saves only small settings in `localStorage`: the filters (`tb-filters-v2`), the theme (`tb-theme`) and
  the last view (`tb-view`). `#today` or `#all` in the address picks the view.
- App colors come from `config.json` (`apps[].color` = `[light, dark]`). Work-type icons are keyed by the `kind`
  text in the `ICONS` map in the template; a kind without an icon still shows as a plain chip.

## Daily routine

1. **During the day:** edit `data.json` only. Do not rebuild or republish after every change.
2. **Once in the evening:**
   - Review each finished item: set `status` to `done`, `closed` and `lastUpdate` to today, clear `waitingOn`
     and `next`.
   - Update `next` and `due` for open items; add new items for new requests, each with a `kind` (work type).
   - Set `asOf` to today.
   - Run `python build.py` and fix anything it reports (unknown status, app missing from `config.json`).
   - Republish the page once (see below).
3. Report back in two or three lines: what changed and what is due on the next work day, with the Today link.

Keep a backup before large edits (`copy data.json data.json.bak-YYYYMMDD`).

## Publishing as claude.ai artifacts

The page is one private artifact. Keep its artifact id in a local note (not in this repo).

1. `get_artifact` for the id to read the live `version`.
2. `publish_files` with that id, `base_version` = that version, and one file:
   `{"as": "index.html", "path": "<absolute path to dist/index.html>"}`.
3. If the version changed since your last publish, read the page first and keep changes you did not make.
4. New artifacts start private. Do not share them unless I ask.

The same files work on any static host; there is nothing server-side.

## Rules

- Real data stays out of git: `data.json`, `config.json` and the photos are ignored on purpose. Use
  `data.sample.json` for examples and tests.
- Do not put passwords, keys, tokens or connection strings in any item.
- Keep the wording short and plain; one line per field.
- Status values are fixed: `blocked`, `waiting`, `next`, `in-progress`, `planned`, `done`.
- When changing the template, check both views in a browser: light and dark, desktop and about 390 px wide,
  tabs and tiles clickable, zero counts disabled, no console errors. Build with `python build.py --sample`
  for screenshots.
- Keep shared pieces (theme switch, tabs, icons, back to top) working in both views.
- New app colors and work types must stay readable in light and dark mode (4.5:1 or better).
