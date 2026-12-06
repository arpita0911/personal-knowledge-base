# Design system: Marginalia

The interface is a reading room: warm paper, plum ink, a library cat. It is meant to feel minimal, feminine, creative and
slightly nostalgic without being sugary: rose is an accent, not a wash. Source of truth for the intent is `docs/product brief.md`;
this file records what the code does. Everything is local: no remote fonts, icons, images or scripts.

## Colour (`frontend/src/styles/tokens.css`)

Tokens are CSS variables. Light is the default; `data-theme="dark"` switches to a deep-plum variant (the toggle is "Lamplight" and
"Daylight"; the choice is remembered in `localStorage`, falling back to the system preference).

| Role | Light | Use |
|---|---|---|
| `--bg` / `--surface` | `#fbf6ee` / `#fffdf8` | Cream page, cards |
| `--ink`, `--ink-2`, `--ink-3` | `#3b2a3d`, `#5e4e62`, `#76667b` | Plum text, secondary, tertiary |
| `--rose`, `--blush` | `#a94a66`, `#f7dce1` | Primary action, citation chips, highlights |
| `--mauve`, `--lav` | `#8d6a91`, `#e8e1f6` | Focus ring, meters, conflict state |
| `--side-bg` | `#3a2b3e` | The "bookcloth" sidebar |
| ok / warn / bad | sage, amber, rose-red pairs | Document and answer states |

Text pairs were checked for at least 4.5:1 contrast in both themes. State is never colour alone: stamps carry words, icons carry
labels.

## Type

* Headings and answers: Palatino Linotype / Book Antiqua / Georgia (a serif already present on Windows), with italic accents.
* Interface: Segoe UI Variable / Segoe UI. Code and numbers: Cascadia Mono / Consolas.
* The answer card sits on faint ruled lines (32 px baseline) like notebook paper.

## Pixel art (`frontend/src/pixel/`)

Sprites are text grids in `sprites.ts` (a palette letter per cell), rendered by `PixelArt.tsx` as inline SVG made of merged
`<rect>` runs with `shape-rendering: crispEdges` and colours taken from CSS variables, so they follow the theme and stay sharp at
any zoom. No image files exist. Characters and objects: **Dewey** the cat (awake, asleep), flower, tulip, book, open book, shelf,
two books, magnifier, sparkles, hearts, star, stamp check. 20 interface icons on an 11 x 11 grid. Sprites appear where they
carry meaning (empty library: Dewey asleep; welcome: Dewey and a speech bubble; loading: Dewey with a twinkling sparkle;
insufficient: magnifier; conflict: sparkle between the two sources) and are decorative (`aria-hidden`) unless given a label.

## Components and screens

* **Sidebar**: brand, three pages (Library, Ask, Experiments), shelves with counts and an add-shelf field, health lines (model, index), theme toggle. Becomes a top bar below 860 px.
* **Library**: dashed pixel-border drop box; summary line; search and status chips; catalogue-card documents with a coloured spine per file type, a status stamp, metadata, tags, a failure note, and icon actions; dialogs for passages, details and delete confirmation (native `<dialog>`).
* **Ask**: welcome with Dewey and suggestions; the question as an italic line with a blush underline; answer card; citation chips; source slips that expand to the passage with the supporting sentence highlighted; amber, lavender and rose banners for insufficient, conflict and error; an expandable "How this answer was built" panel; a sticky composer with configuration menu; history column.
* **Experiments**: run picker, arm legend, metric rows with bars on a shared axis, interval whiskers, star on the best arm, category heat table, run facts.

## Motion and accessibility

* Motion is small and purposeful: hover lifts, a bobbing icon while dragging a file, a twinkling sparkle while thinking, bars that grow. `prefers-reduced-motion` turns all of it off.
* Keyboard: visible focus rings, logical tab order, skip link, Enter/Space on the drop box, Escape in dialogs (native behaviour), Enter to ask.
* Semantics: landmarks, `aria-live` for status and toasts, labelled icon buttons, tables with header scopes, `role="img"` with descriptions on meters and bars.
* Layout: fluid down to 360 px; cards, banners and the source comparison stack on phones.

## What was inspected

Static server-side renders of the Library (empty and populated), Ask (welcome, answered, insufficient, conflict, error and loading),
and Experiments (empty and with a sample run), screenshotted in headless Edge. All except the empty Experiments page were viewed at
desktop width in the light theme; the dark theme was viewed for the Library, an answered question and Experiments; phone width (390 px) was viewed
for the Library and the conflict answer. The Experiments sample values are synthetic and exist only to check layout. The details dialog and every interactive behaviour were
not inspected in a browser (`docs/limitations.md`).
