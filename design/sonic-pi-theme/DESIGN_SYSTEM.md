# Sonic Pi design system — specification for a Tidal Studio theme

Extracted 2026-12-15 from Sonic Pi's published theme definitions
(`app/gui/model/sonicpitheme.cpp`, `darkTheme()` / `lightTheme()`,
[sonic-pi-net/sonic-pi](https://github.com/sonic-pi-net/sonic-pi/blob/dev/app/gui/model/sonicpitheme.cpp))
and its official site and tutorial ([sonic-pi.net](https://sonic-pi.net/code.html)).

**Measured** = value read from Sonic Pi's theme source.
**Estimated** = adaptation for Tidal Studio (Sonic Pi is a native Qt app;
spacing, radii and shadows have no direct source values, so they are chosen
to reproduce its look). Every token in `tokens.json` carries this mark.

This is an original specification inspired by Sonic Pi's visual system.
No Sonic Pi code, assets, icons or fonts are included. Licences: Sonic Pi
app MIT, web/plugin AGPL-3.0, documentation CC BY-SA 4.0, samples CC0;
Hack (its GUI font) MIT / Bitstream Vera.

---

## 1. Character

- **A stage instrument, not a document.** The dark scheme is pure black
  so the app disappears in a dark room; colour is signal, not decoration.
- **One loud accent.** Deeppink is reserved for what matters: transport,
  selection, caret, scope trace, current buffer, links, symbols. If
  everything is pink, nothing is.
- **Colour encodes role, consistently.** Pink = play / selected / symbol.
  Blue = hover / number / second channel. Gold = keyword. Green = string.
  Orange = data / editor controls. Grey = chrome and comments. Red = error.
  The same colour always means the same thing, in editor, log and chrome.
- **Monospace everywhere.** Code, log, help and buttons share one mono
  face. That is a large part of the identity; a proportional UI font
  would break it.
- **Rectangles and hairlines.** Panes butt against each other, tabs are
  square, surfaces are flat. Separation comes from background steps
  (black → #1e1e1e → #5e5e5e) and 1px borders, never from shadows or
  floating cards.
- **Built to be read at a distance and by everyone.** Large transport
  controls, high contrast, visible focus, keyboard and screen-reader
  support in the original. Keep that bar when applying the theme.

## 2. Palette

### 2.1 Dark scheme (primary, measured)

| Token | Value | Role |
| --- | --- | --- |
| accent | `#ff1493` (deeppink) | Transport, selection, caret, scope, selected tab/menu, links, symbols, function names |
| accent text | `#ffffff` | Text on accent fills |
| background | `#000000` | Window, panes, editor, log, scope |
| surface | `#1e1e1e` | Base, menus, menu bar, window border |
| surface raised | `#5e5e5e` | Buttons, tabs, tooltips, alternate base, slider track |
| surface sunken | `#0d0d0d` | Caret line, internal borders, shadow |
| foreground | `#ededed` | Window/editor text |
| foreground strong | `#ffffff` | Default code text, button/tab text |
| foreground muted | `#5e5e5e` | Comments, line numbers |
| blue | `#4c83ff` | Numbers, hover, scrollbar hover, scope channel 2, status text, indent guides |
| gold | `#fbde2d` | Keywords |
| orange | `#ff8c00` (darkorange) | Cue data, log fills |
| green | `#61ce3c` | Strings, regex |
| warning | `#ff0000` | Errors, backticks |

Usage: black ground first, grey chrome second, pink last and least.
A screen in this theme should read as mostly black, some grey, a few
pink and signal-colour marks. Body text is `#ededed`/`#ffffff`; pink and
blue are fills, traces and large or short text, not paragraphs.

### 2.2 Light scheme (measured)

Same accent and signal logic on white: background `#ffffff`, surface
`#ededed`, raised `#d3d3d3`, foreground `#5e5e5e`, margin `#d3d3d3`.
Differences that matter: keywords turn **orange** `#ff8c00` (yellow would
vanish on white), numbers use darker blue `#0070e0` for text contrast
(4.8:1 on white, where `#1e90ff` is 3.2:1 — Sonic Pi's own note), hover
blue is `#1e90ff`, caret line is white (i.e. no visible band).

### 2.3 Syntax (measured)

| Role | Dark | Light |
| --- | --- | --- |
| Default | `#ffffff` | `#5e5e5e` |
| Comment | `#5e5e5e` | `#5e5e5e` |
| Keyword | `#fbde2d` | `#ff8c00` |
| Function / method | `#ff1493` | `#ff1493` |
| Symbol | `#ff1493` | `#ff1493` |
| Number | `#4c83ff` | `#0070e0` |
| String / regex | `#61ce3c` | `#61ce3c` |
| Error | `#ff0000` | `#ff0000` |
| Caret | `#ff1493` | `#ff1493` |
| Selection | `#ff1493` fill, white text | same |
| Matched brace | `#ff1493` on `#ededed` | same |
| Indent guides | `#4c83ff` | `#1e90ff` |

Mapping to TidalCycles: keywords (`d1`, `stack`, `cat`, control keywords)
gold; function names pink; sample/synth/control names pink (the symbol
role); numbers blue; strings green; comments grey; operators stay in the
default foreground (estimated — Sonic Pi does not colour them separately).

### 2.4 Log and cue colours (measured)

Log rows are solid colour chips with white monospace text: grey `#5e5e5e`
info, pink `#ff1493` cue path / highlighted, orange `#ff8c00` cue data,
blue `#4c83ff` level, and the one inversion: red `#ff0000` text on white
for errors in the dark scheme. Dense rows, no card chrome, no icons
needed — colour plus position carries the meaning, text carries the rest.

## 3. Typography

- **Family (measured):** Hack on all platforms, for editor, log, help
  and chrome. Fallbacks: Menlo, Bitstream Vera Sans Mono, monospace.
  Hack is open source (MIT / Bitstream Vera); bundle under its licence
  or use fallbacks. Do not substitute a proportional font for chrome.
- **Sizes (estimated):** editor 15px default with user zoom (Sonic Pi
  ships Size + / Size − controls; keep equivalent zoom), UI 13px,
  small/status 11px, titles 16px. Line height 1.45 editor, 1.4 UI.
- **Weight (estimated):** regular 400 almost everywhere; bold 700
  sparingly. Hierarchy comes from colour and position, not weight.
- **Case:** control labels as plain words (Run, Stop, Save, Record).
  No letter-spaced uppercase micro-labels; that is a different design
  language.

## 4. Spacing, shape, elevation (spacing estimated; cut corners measured)

- 4px base unit; 4 / 8 / 12 / 16 / 24px steps. Controls padded
  6px × 12px. Panes separated by hairlines with a 2px gap at most.
- **Cut corners (measured, Sonic Pi web app/site CSS).** The signature
  shape: the **top-right and bottom-left corners are cut off at 45°**,
  the other two stay square. It marks the app's "chosen things" and its
  primary actions. Measured cut sizes (`--cut`, the leg of the cut):
  6px on a segmented control's chosen button (tray 8px); 7px on the
  buffer number box, SET/JAM/metro chips, dialog close and toast; 9px
  on site/primary buttons and the active list item; 10px on theme
  scheme buttons; 12px on dialogs and the theme menu. In CSS:
  `clip-path: polygon(0 0, calc(100% - var(--cut)) 0, 100% var(--cut),
  100% 100%, var(--cut) 100%, 0 calc(100% - var(--cut)))` with
  `border-radius: 0`. A bordered cut shape has its edge drawn across
  each cut as a stripe in the edge colour (width
  `calc(var(--cut) * 0.7071 + border-width)` along the diagonal), and
  that edge colour follows hover/pressed like the straight borders do.
  Clip-path also clips any focus ring or shadow round the shape, so
  keyboard focus on a cut control is shown by underlining (segmented
  control) or by the fill/edge colour, never by an outline.
  Nuance: ordinary in-app chips (top-bar tabs, mini buttons) are the
  rounded exception in the web app (8px radius, 2px border); the cut
  belongs to chosen/primary/segmented things. For Tidal Studio's
  transport and primary buttons, use the cut (9px) — that is the
  recognisable Sonic Pi silhouette.
- Radius: 0 on panes, editor, log and cut shapes. 3px maximum on
  inputs. 6px on dialogs/popovers only where not cut. Never
  pill-shaped.
- Borders: 1px hairlines (`#1e1e1e` outer, `#0d0d0d` internal in dark;
  white button borders in dark scheme are measured and part of the look).
- Shadows: none on surfaces. One soft shadow for true overlays only:
  `0 4px 16px rgba(0,0,0,0.6)` dark, `rgba(0,0,0,0.25)` light.
- Density: compact and information-first. The log and editor are the
  product; chrome stays thin.

## 5. Components

### Transport (Run / Stop / Save / Record)
The loudest element on screen: large pink buttons, white glyph + label,
grouped together, **top-right and bottom-left corners cut at 45°**
(9px cut, §4). In Tidal Studio: Play/Stop and each view's primary
action take the accent fill. Nothing else competes with them.

### Secondary controls, grouped by colour
Classic Sonic Pi colour-codes control groups: pink = play controls,
orange = editor controls (text size etc.), blue = info/help/preferences.
Apply the same grouping logic: a control's colour says which family it
belongs to, consistently across views. Default state is grey
(`#5e5e5e` fill, white text); colour appears on hover (blue), press and
selection (pink), or as the group's identity where the original does so.

### Editor
Black (dark) / white (light) ground, syntax palette above, pink caret,
solid pink selection with white text, caret line `#0d0d0d`, grey line
numbers on the ground colour, blue indent guides, pink find-match and
marker fills, blue syntax-error markers. Zoom controls visible.
Live-execution flash/markers, if Tidal Studio has them, in accent pink.

### Tabs / buffers
Grey fill, white text; the buffer number box is cut at the
top-right and bottom-left corners (7px, §4); selected tab solid pink
with white text.
Always visible, numbered or named, never hidden behind a menu.

### Panels (log, help, preferences, mixer)
Flat panes on the ground colour with hairline internal borders; headers
in surface grey or plain text, not cards. Sliders: pink handle, grey
track. Scrollbars: dark thumb on ground-colour track, blue on hover.
Menus: surface background, light text, selected item solid pink.
Status bar: ground colour, blue text (dark scheme, measured).
Tooltips: grey fill, white text (dark) / light grey, black text (light).

### Scope / waveform / meters
Trace in accent pink, second channel blue, on black. No grid glow, no
gradient fills: a bright line on black is the whole effect.

### Dialogs and popovers
Surface background, hairline border, 6px radius, the one allowed shadow.
Primary button pink, secondary grey, hover blue.

## 6. States (measured unless noted)

| State | Treatment |
| --- | --- |
| Hover | Fill turns blue (`#4c83ff` dark, `#1e90ff` light) — not a lighter grey |
| Pressed | Solid pink fill |
| Selected (tab, menu, list) | Solid pink fill, white text |
| Focus | Always visible: 2px accent ring on uncut controls; on cut-corner controls the ring is clipped away, so underline + edge colour instead (measured) |
| Disabled | 45% opacity, no colour change (estimated) |
| Error | Red text/fill as in §2.4; syntax errors blue markers, runtime errors pink in the original's log language |

## 7. Do / don't

**Do**
- Keep the ground pure black (dark) or pure white (light); the greys
  are steps above it, not tints of a brand colour.
- Spend pink like it costs money: transport, selection, caret, scope,
  current tab, symbols. Then stop.
- Let hover go blue and selection go pink, everywhere, without exception.
- Set everything in the mono face, chrome included.
- Keep panes rectangular, flat and hairline-separated; density over air.
- Cut the top-right and bottom-left corners (45°) of primary/chosen
  controls, edge stripe across each cut; square corners elsewhere.
- Pair colour with label or position so meaning survives colour-blindness
  and greyscale (Sonic Pi ships high-contrast and accessible modes;
  a theme that only works in full colour has missed the point).

**Don't**
- No gradients, glows, glass, blur or drop shadows on surfaces.
- No rounded cards, pills, or floating panels.
- No proportional UI font, no letter-spaced uppercase labels.
- No extra accent hues: blue, gold, orange, green and red already have
  jobs; a sixth colour needs a job description first.
- No pink body text or pink-on-grey small text; pink is a fill and a
  signal, body text stays foreground.
- Don't copy Sonic Pi's icons, logo, samples or code into Tidal Studio;
  this theme is the visual system, re-expressed. (Licences in README.)

## 8. Applying it

See `README.md` in this folder for step-by-step instructions for Claude:
map `--sp-*` variables from `theme.css` onto Tidal Studio's existing
theme variables, register `sonic-pi-dark` and `sonic-pi-light` beside
the existing themes, keep the default unchanged, and verify with
screenshots of editor, transport, tabs and log in both schemes.

## 9. All six Sonic Pi schemes

Sonic Pi v5 ships **six colour schemes** — the `ColourScheme` enum in
`app/gui/model/sonicpitheme.h`: Light, Dark, High Contrast, Mild Dark,
Phosphor and Signal. The web version is a port of the same source
(`app/web/app/src/theme.js` reads the schemes generated from the native
theme definitions), so there is no separate web palette; the plugin
uses the same GUI. Editor/syntax colours are part of each scheme, not a
separate theme axis. Two further axes exist but are **not themes**:
the icon set (Classic vs Pro, pairing with every scheme) and global
filters layered over any scheme (hue rotation, hue spread 0–100,
monochrome, invert). A Tidal Studio implementation may offer the
filters later; the six schemes below are the themes to register:
`sonic-pi-light`, `sonic-pi-dark`, `sonic-pi-high-contrast`,
`sonic-pi-mild-dark`, `sonic-pi-phosphor`, `sonic-pi-signal`.
Dark and Light are specified in §2; the other four follow. All values
measured from `highContrastTheme()`, `mildDarkTheme()`,
`phosphorTheme()` and `signalTheme()` unless noted. Mild Dark, Phosphor
and Signal derive from a desaturated Dark base in the source; chrome
surfaces they do not override are mapped here to each scheme's own
control/border colours.

### 9.1 High Contrast (`sonic-pi-high-contrast`)
Maximum legibility on white: ground `#ffffff`, text `#000000`, plum
accent `#99004a` (transport, selection, caret, scope, symbols), blue
`#003cc7` (numbers, hover, scope 2, indent guides), keyword/cue-data
`#4f4303`, strings `#285516`, comments black, caret line `#ededed`,
buttons/tabs black-grey (`#2b2b2b` / `#000000`) with white text, log
chips plum/blue/`#4f4303` with white text, error `#d00000` on white.
This is the accessibility scheme: keep its contrast ratios intact.

### 9.2 Mild Dark (`sonic-pi-mild-dark`)
Low-contrast dark, adapted in Sonic Pi from a community contribution:
ground `#1e1e1e`, text `#d4d4d4`, muted salmon accent `#ce9178`
(hover also salmon, not blue), numbers/scope 2 `#9cdcfe`, keywords
`#fad870`, strings `#6a9955`, comments/margin `#6a7a6a`, border
`#4d4d4d`, control surface `#2e2e2e`, cue data amber `#ffdc73`,
error rose `#ff7396` on `#6b3b47`. Text on accent fills is the ground
colour, not white.

### 9.3 Phosphor (`sonic-pi-phosphor`)
Green-CRT: ground `#0a0e0a`, text `#64d450`, neon accent `#39ff14`
(caret, scope, symbols, functions), amber `#f5c451` as the only second
hue (numbers, keywords, scope 2, cue data, errors), strings `#5fb550`,
comments `#3e5939`, border `#1d291b`, surfaces `#12210f`, selection
`#173012`, selected tab dimmed to `#3b7d2f` so it does not glare,
hover mid-green `#3b7d2f`. All greens share one hue in the source and
differ by saturation/value; preserve that discipline.

### 9.4 Signal (`sonic-pi-signal`)
High-contrast blue-and-gold: ground `#000000`, text `#ffffff`, blue
`#1e90ff` primary accent (selection, caret, scope, symbols, numbers,
hover), gold `#ffd700` secondary (keywords, functions, strings,
scope 2, cue data with black text), comments `#8a8a8a`, border
`#2a2a2a`, control surface `#141414`, menus `#0a0a0a`, buttons black
ringed in blue. Two signature colours over stark black/white.

### 9.5 Shared across schemes
Typography, spacing, shape, component rules and state logic from
§3–§6 apply unchanged; only the colour roles move. In every scheme:
accent = transport/selection/caret/scope, hover and selected are
solid fills, syntax roles keep their jobs even when the hue changes
(e.g. strings are gold in Signal, amber-adjacent in Phosphor).
