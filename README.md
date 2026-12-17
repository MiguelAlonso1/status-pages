# Status pages

One small, self-contained HTML page that shows a team's open work at a glance, with two views:

- **Today** (`#today`, the default): what is overdue, due today, due next work day, blocked, waiting on others,
  in progress, next up and done today, one tab at a time, with an app filter.
- **All items** (`#all`): tiles per state, tabs (All open, Blocked, Waiting, Next up, In progress, Planned, Done,
  Everything), more filters (app, work type, dates, search, states) and "Copy as bullets".

I created this for personal use, to keep track of my own work across several apps and to prepare for
stand-up and check-in meetings. I host the page as a private claude.ai artifact, but it is a plain HTML file
and opens in any browser.

## Features

- One JSON file (`data.json`) holds every item; a small Python script fills one HTML template with it.
- The page is a single file: styles, script, data and the optional photo are all inside it.
- Today / All items switch at the top; the view is in the address (`#today`, `#all`) and remembered.
- Each app has its own color (card stripe, app chip, filter dot, section heading), set in `config.json`.
- Each item has a work type (Mockup, New page, DB script, Security scan, Pipeline, Deploy and so on) shown as a
  chip with an icon, and a Work type filter.
- Icons on the view switch, tiles and tabs; clickable count tiles; zero counts are disabled; sticky tab bar;
  "Back to top" button.
- Light / Dark / System theme switch with sun, moon and monitor icons; the choice is remembered.
- Keyboard friendly (arrow keys move between tabs) and readable at phone width.
- No framework and no build tools beyond Python 3. Fonts come from Google Fonts.

## Quick start

```bash
python build.py --sample        # builds dist/ from data.sample.json + config.example.json
```

Open `dist/index.html` in a browser.

For real use:

1. Copy `config.example.json` to `config.json` and set the title, the line under the photo, the apps and the
   work-item link pattern (`{id}` is replaced by the item number). Each app has a `color` pair:
   `[light mode, dark mode]`; keep at least 4.5:1 contrast for the chip text.
2. Copy `data.sample.json` to `data.json` and replace the items with your own.
3. Optional: put a small square photo next to `build.py` as `me-avatar.jpg` (about 160 px) and `me-icon.png`
   (about 64 px, the page icon).
4. Run `python build.py`.

`data.json`, `config.json`, the photos and `dist/` are git-ignored, so real data never ends up in the repo.

## Item format

| Field | Meaning |
|---|---|
| `app` | One of the `key` values in `config.json` `apps` (`All` = cross-app) |
| `title` | Short description |
| `kind` | Work type label, for example `Mockup`, `New page`, `UI change`, `Bug fix`, `DB script`, `Security scan`, `Deploy`, `Pipeline`, `Config`, `Upgrade`, `Docs`, `Follow-up`, `Report`, `Research` |
| `status` | `blocked`, `waiting`, `next`, `in-progress`, `planned` or `done` |
| `waitingOn` | Who or what it waits on |
| `due` | `YYYY-MM-DD` or empty |
| `ado` | Work item numbers (links use `workItemUrl`) |
| `refs` | Other references shown as code chips (tickets, requests) |
| `lastUpdate` | `YYYY-MM-DD` of the last change |
| `closed` | `YYYY-MM-DD` when it was done |
| `done` / `next` / `notes` | What was done, the next step, anything else |

`asOf` at the top of the file is the date the data was last reviewed.

For agents that keep these pages up to date, see [AGENTS.md](AGENTS.md).

## License

MIT, see [LICENSE](LICENSE).
