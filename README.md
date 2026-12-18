# Fallen Lineage Codex

An independent community reference and build-planning website for Fallen
Lineage, the turn-based Roblox RPG by odanos. The site brings classes, races,
skill trees, equipment, gems, pets, and mechanics into a searchable static guide.

**GitHub Pages:** https://calebl605.github.io/fallen-lineage-codex/

## Features

- Searchable reference pages and class/build detail views.
- An interactive skill-tree planner and character build creator.
- Build examples with explicit mechanics notes and uncertainty markers.
- JSON reference/build data and a knowledge-gap tracker.
- Responsive navigation and a feedback form using the existing external
  FormSubmit service.

This is a community guide, not the game itself or an official odanos/Roblox
publication. Game updates can make entries stale. The site distinguishes
documented values from unresolved questions; see [Sources](sources.html),
[Knowledge gaps](knowledge-gaps.html), and [Update log](updates.html).

## Run locally

No dependency installation or compilation is needed. Serve the repository root
so browser requests for local JSON work consistently:

```bash
git clone https://github.com/CalebL605/fallen-lineage-codex.git
cd fallen-lineage-codex
python -m http.server 8000
```

Open `http://localhost:8000`. Use `python3` instead of `python` if required by
your environment. Serving over HTTP is preferable to opening `file://` pages.

## Project map

| Files | Responsibility |
| --- | --- |
| `index.html` and reference `.html` pages | Content, navigation, and accessible page structure |
| `site.css`, `site.js` | Shared styling, embedded search index, filtering, and page interactions |
| `tree-planner.html`, `tree-planner.css`, `tree-planner.js` | Interactive tree-planning UI |
| `tree-data.js` | Reference tree data |
| `tree-build.js`, `build-stats.js` | Build and stat interactions |
| `build-creator.html`, `builder-dashboard.css` | Character/build authoring interface |
| `build-*.json` | Saved build examples |
| `knowledge-gaps.html`, `.json`, `.css` | Evidence gaps and unresolved mechanics |
| `sources.html`, `updates.html`, `inventory.json` | Sources, update notes, and a recorded content inventory |

`inventory.json` is a saved inventory and can lag behind later content changes;
the actual files and pages are the source of truth.

## GitHub Pages deployment

This repository publishes directly from the `main` branch root. In repository
Settings → Pages, select **Deploy from a branch**, **main**, and **/(root)**.
The `.nojekyll` file tells Pages to serve the files without Jekyll processing.
Internal assets and navigation use relative paths so the site can run beneath
the `/fallen-lineage-codex/` project path.

The feedback form retains the existing FormSubmit destination; its fallback
return URL was updated for GitHub Pages. Sending feedback depends on that
third-party service. No feedback messages are sent as part of deployment checks.

## Editing and checks

### Announcement review: December 17, 2026

All announcement posts since the December 6 game-content update were reviewed
in both odanos announcement channels. Four new Fallen Lineage posts were found:
the December 9 Winterfeast patch, `WINTER`, `ONEMORE`, and the December 15
development announcement. The server-wide channel had no newer posts.

The Update Log includes the complete factual summaries. The home page and
relevant reference pages reflect the announced event and fixes. Plans for a new
Fallen Lineage are explicitly separate from the existing game's mechanics.
The final bug patch was announced as planned; its release was not confirmed by
any later announcement in the reviewed window. This was an announcement review,
not a fresh audit of every tooltip or help thread.

The structured facts and source-message links are in `announcements.json`.
After editing that file, run `python scripts/sync_announcements.py` to refresh
the summaries and search entries. The script uses only Python's standard
library and preserves the saved build JSON files and existing reference data.

Edit content and the matching search/reference data together. Some reference
tables are embedded in JavaScript or HTML, so changing a JSON file alone may
not update every displayed value. Keep source notes and uncertainty markers
when revising game mechanics.

Before publishing, check JavaScript syntax, parse the JSON files, check local
asset links, and exercise search, navigation, the tree planner, and build
creation in a browser. This static snapshot does not include a package-managed
test or build pipeline.

## Source and attribution

Migrated on December 10, 2026 from the local website source used for the existing
Fallen Lineage Codex deployment. The content includes reference material,
community evidence, and assisted authoring; the site's source/evidence notes
are retained. Game names, artwork, and referenced third-party materials belong
to their respective owners. This migration does not claim ownership of the game
or grant a new license to third-party material.
