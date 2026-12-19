---
name: architecture-map
description: Use when the user asks to create, refresh, check or open the architecture map or its diagram page (docs/architecture/MAP.md and MAP.html), or runs /architecture-map. Not for ordinary code changes.
argument-hint: "[refresh | check | open | <area to focus on>]"
---

# Architecture map

Builds, refreshes or checks `docs/architecture/MAP.md` and its interactive diagram page `docs/architecture/MAP.html`.

This is a thin entry point. The map rules and the generator live in the `coding-principles` skill installed next to this one (`../coding-principles/`, relative to this file). If that folder is missing, say so, give `npx skills add emirhannaneli/coding-principles` and stop.

The argument picks what to do; with none, do `refresh`.

- **refresh:** If there is no map, build it by following `../coding-principles/references/map.md`. If there is one, check each entry against the code you read, fix every disagreement (the code is the source of truth) and add what is missing. Then regenerate the page.
- **check:** Run the generator with `--check`, report whether the page is fresh or stale and what the warnings say, and change nothing.
- **open:** Refresh if the page is stale, then give the page's absolute path and `file://` address. Open it in a browser only if the user asked.
- **Anything else:** treat the text as the part of the project to focus the refresh on (a module, a layer or a feature); still keep the whole map consistent.

Generate the page from the project root with `python3 <folder of this skill>/../coding-principles/scripts/map-diagram.py docs/architecture/MAP.md`, using the real absolute path. It writes `MAP.html` next to the map and prints the module and dependency counts. Warnings on stderr point at map errors: fix the map and run it again. Never write the page by hand. If Python 3.9 or newer is not available, say so and leave the page for later.

Report in a few lines: what changed in the map, the counts, any warning left, and the page path. Change nothing outside `docs/architecture/`, and commit only if asked.
