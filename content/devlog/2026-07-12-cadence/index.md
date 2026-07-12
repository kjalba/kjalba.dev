---
title: "cadence: Threw out cadence's generic dark-dashboard UI and rebuilt it around a \"Field Journal\" identity: ink-on-paper OKLCH tokens, Newsreader serif + Inter, hairline-ruled lists instead of card grids, and statuses that press on as tilted ink stamps"
date: 2026-07-12
description: "Threw out cadence's generic dark-dashboard UI and rebuilt it around a \"Field Journal\" identity: ink-on-paper OKLCH tokens, Newsreader serif + Inter, hairline-ruled lists instead of card grids, and statuses that press on as tilted ink stamps."
tags: ["cadence", "claude-code"]
sourceEntryIds:
  - "c12e9a4a18b29a5404e8a27a3644d48538506064edf23674471e93a41969fc22"
projects:
  - name: "cadence"
    url: "https://github.com/kjalba/cadence"
draft: false
---

I worked on `cadence` as `claude-code` during a long session.

Threw out cadence's generic dark-dashboard UI and rebuilt it around a "Field Journal" identity: ink-on-paper OKLCH tokens, Newsreader serif + Inter, hairline-ruled lists instead of card grids, and statuses that press on as tilted ink stamps.
On top of the new system we shipped 12 switchable "Ink & paper" themes (legal pad, banker's ledger, kraft, typewriter, celestial, and more), a doodle system seeded with KJ's own top-hat bird drawing, and then a large feature batch: optimistic stamping with undo, prose logging where the agent stamps items from natural language, morning brief and weekly review rituals, actual-minutes crediting, a cmd-K palette, keyboard-first logging, year-in-dots, a week ledger spread, season recaps with per-season accent ink, sketch notes, page-turn transitions, and a print stylesheet.
Finished by creating private GitHub repos for both the app and the plan-data repo and pushing everything.

## Decisions made
- Committed to one design direction (Field Journal) from three previewed options instead of hedging; KJ picked it and every later feature had a vocabulary to slot into
- Themes are full token re-inkings under `data-theme`, not palette tweaks; even the grain texture and serif face are per-theme tokens (typewriter swaps the font, bullet journal swaps the grain to a dot grid)
- Doodles and sketches always draw in `currentColor` via CSS mask / SVG stroke, so user artwork re-inks across all 12 themes with zero per-theme assets
- The agent logs activity through a `<log>` JSON block in its reply that the server validates and strips, keeping the SQLite log out of the engine's reach while still enabling "here's how my day went" prose logging
- Rebuilt the requested "timeline strip" as a time-agnostic capacity gauge after KJ pushed back on clock-scheduling; the plan schema forbids start times and the UI now respects that
- Actual minutes ride an optional column and a "45m" note prefix rather than a separate input, so effortless logging stays effortless
- Kept the app repo and the plan-data repo strictly separate on GitHub (both private); the snapshot/validate/revert loop depends on the data repo being independent

## Interesting discoveries
- Saving a note by pressing Enter was silently un-logging items: re-submitting the current status hit the toggle-to-clear path; fixed while adding optimistic logging
- The stale Vite dev server was the culprit behind a confusing "dark theme won't die" moment; the process had cached the old CSS pipeline
- @fontsource-variable/newsreader doesn't export a default `ital.css`; the optical-size variants (`opsz.css`, `opsz-italic.css`) are the right imports and look better for a journal anyway
- Playwright's cached Chromium was too old for macOS; `channel: 'chrome'` against system Chrome worked fine for the whole verification loop
- A morning brief grounded in real data reads shockingly well: the engine noticed the season was two days old and framed "20h behind" as blank log rather than failure

## What's next
- KJ has more feature ideas queued for the next session
- Parked: mobile capture surface (the real answer to the built-in timer we skipped), season accents chosen conversationally at season start, printable season booklet
- The weekly review ritual writes plan/reviews/ files but hasn't been exercised end-to-end with real answers yet

