# Sonic Pi design system, as a Tidal Studio theme

A theme specification extracted from [Sonic Pi](https://sonic-pi.net/code.html)'s
visual system, so Tidal Studio can wear it as an optional theme. This folder
is the spec; applying it is a separate step (see "How to apply" below).

## Files

| File | What it is |
| --- | --- |
| `DESIGN_SYSTEM.md` | The full specification: palette, typography, components, states, do / don't. |
| `tokens.json` | Structured design tokens (colour, type, spacing, radii, shadows, syntax), each marked `measured` or `estimated`. |
| `theme.css` | Ready-to-use CSS variables for all six Sonic Pi schemes: `sonic-pi-dark`, `sonic-pi-light`, `sonic-pi-high-contrast`, `sonic-pi-mild-dark`, `sonic-pi-phosphor`, `sonic-pi-signal`. |
| `preview.html` | Self-contained preview of all six themes, their components and the animated graphics (scope, spectrum/EQ, level meters, beat) plus window/panel chrome icons. Open it directly in a browser (double-click the file); the CSS is embedded, no server or dependencies needed. |
| `README.md` | This file: what it is and how to apply it. |

## Where the values come from

Colour values marked **measured** were read on 2026-12-15 from Sonic Pi's
published theme definitions
(`app/gui/model/sonicpitheme.cpp` in
[sonic-pi-net/sonic-pi](https://github.com/sonic-pi-net/sonic-pi/blob/dev/app/gui/model/sonicpitheme.cpp)).
Sonic Pi v5 ships six colour schemes (the `ColourScheme` enum in
`sonicpitheme.h`): **Light, Dark, High Contrast, Mild Dark, Phosphor
and Signal** — all six are in this folder. The web version ports the
same source (`app/web/app/src/theme.js`), so there is no separate web
palette. Editor/syntax colours belong to each scheme. The Classic/Pro
icon set and the global filters (hue rotation, hue spread, monochrome,
invert) are independent axes in Sonic Pi, not extra themes.
The dark scheme is the primary one: pure black ground, deeppink accent,
blue / gold / orange / green signal colours.

Typography, radii, button-chip, kicker and shadow rules marked
**measured** were validated on 2026-12-15 against the published
sonic-pi.net CSS: two typographic voices (system-ui prose/UI, Hack for
code only), scale 56/30/22/19/15/13/11 with code 13px and editor base
18px; radii 4/8/999px (pill on toggles, chapter chips, find bar);
outline button-chip (2px border, no fill; pink fill only
primary/selected; hover tints border and text); kicker 11px/700
uppercase tracking 0.1em in the second colour; popovers shadowless,
shadow only on the video play button. Remaining **estimated** values
(spacing, line heights) are adaptations for Tidal Studio surfaces
Sonic Pi does not have.

## Component inventory

`DESIGN_SYSTEM.md` §10 inventories every Sonic Pi object: transport
pulsadores (Run/Stop/Record), metro/BPM/tap/Link, beat indicator,
animated scope (mono/stereo/Lissajous), spectrum/EQ bars, level/volume
meters with the limiter wall, arc-dial knobs, sliders, tracks/mixer,
metrics, piano roll, panels, dialogs, toast, find bar, and the window
and panel chrome icons (maximize, minimize/restore, fullscreen,
close, collapse/expand chevrons, resize dividers). Tokens are in
`tokens.json` under `component.objects`, `component.animatedGraphics`
and `component.windowChrome`; variables in `theme.css`
(`--sp-meter-*`, `--sp-spectrum-*`, `--sp-beat`, `--sp-record`,
`--sp-icon-*`, `--sp-scope-*`).

## How to apply (instructions for Claude)

Goal: add Sonic Pi as a selectable theme in Tidal Studio without changing
the default theme or any behaviour.

1. Read `DESIGN_SYSTEM.md` and `tokens.json` in this folder first.
2. Find Tidal Studio's existing theme mechanism (CSS variables / theme
   definitions). Map the `--sp-*` variables in `theme.css` onto the
   existing semantic variables one-to-one; do not rename existing
   variables and do not hard-code hex values in components.
3. Register all six themes — `sonic-pi-dark` (primary),
   `sonic-pi-light`, `sonic-pi-high-contrast`, `sonic-pi-mild-dark`,
   `sonic-pi-phosphor`, `sonic-pi-signal` — alongside the existing
   ones, selectable wherever themes are chosen. Keep the current
   default unchanged. Per-scheme palettes are in `DESIGN_SYSTEM.md` §9;
   the component rules below apply to every scheme, with each scheme's
   accent/hover colours substituted (e.g. hover is salmon in Mild
   Dark, mid-green in Phosphor, blue in Signal and High Contrast).
4. Apply the component rules, not just the palette:
   - Transport / primary actions (Play, Stop) take the solid pink fill
     with white label. Secondary controls are outline button-chips:
     2px border, no fill; hover tints border and text pink without
     filling; pink fill only when pressed or selected. Toggles,
     chapter chips and the find bar are the pill family (999px).
   - Editor: black background, white default text, pink caret and
     selection, syntax colours from the `--sp-syntax-*` variables
     (keywords gold, functions and symbols pink, numbers blue, strings
     green, comments grey).
   - Tabs: grey fill, white text, selected tab solid pink.
   - Log/console rows: colour-coded chips (grey info, pink cue path,
     orange cue data, blue level, red error), monospace, dense.
   - Waveform/scope traces: pink, second channel blue, on black.
   - Sliders: pink handle on grey track. Scrollbars: dark thumb,
     blue on hover.
   - Shape: square panes, hairline borders, no floating cards, no
     shadows (popovers included; only the video play button casts
     one). Radii 4/8px, pill 999px only on toggles/chapter
     chips/find bar. Primary/chosen controls have the top-right and
     bottom-left corners cut at 45° (`--sp-cut*` variables, edge
     stripe across each cut; see DESIGN_SYSTEM.md §4).
   - Type: two voices — `--sp-font-ui` is system-ui for prose/chrome,
     `--sp-font-mono` (Hack) for code only. Scale
     56/30/22/19/15/13/11, code 13px, editor base 18px; keep editor
     zoom controls. Section labels use the kicker (11px/700
     uppercase, tracking 0.1em, second colour).
5. Accessibility: focus ring always visible (2px, `--sp-focus-ring`);
   do not rely on colour alone where Sonic Pi pairs it with a label or
   position. Contrast (measured on white): pink text 3.64:1, string
   green 2.02:1, light keyword orange 2.33:1 — use them as
   fill/signal, never as small text in the light scheme; body text
   stays `--sp-foreground`.
6. Verify all six schemes render, the theme switch persists like the
   existing themes, and nothing outside theming changed. Screenshot
   editor, transport, tabs and log in each scheme for review.

If Tidal Studio's UI is not CSS-variable driven in some surface (native
widgets, canvas, editor theme format), translate the same tokens into
that surface's format from `tokens.json` rather than approximating from
the CSS.

## Principles in one paragraph

Black stage, one loud accent. Sonic Pi's interface is built for dark
rooms and classrooms at once: a pure black (or pure white) ground, grey
chrome in two steps, and deeppink reserved for what matters — transport,
selection, caret, scope, the current buffer. Blue means hover and
numbers, gold means keywords, green means strings, orange means data.
Two type voices — system-ui prose, Hack code — rectangular and flat;
colour, not shadow or weight, carries the hierarchy. See `DESIGN_SYSTEM.md` for the full spec.

## Licences

This folder is an original specification inspired by Sonic Pi's visual
system. It contains **no Sonic Pi code, assets, icons or fonts**, and
copying those would need their licences: Sonic Pi app MIT, web and
plugin AGPL-3.0, documentation CC BY-SA 4.0, samples CC0. Hack, Sonic
Pi's GUI font, is open source under the MIT / Bitstream Vera licence;
if Tidal Studio bundles it, do so under its own licence, or rely on the
fallback mono stack in `theme.css`. Colour values themselves are facts
read from the published theme definitions and are credited above.
