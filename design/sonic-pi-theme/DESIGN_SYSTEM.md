# Sonic Pi design system — specification for a Tidal Studio theme

Extracted 2026-12-15 from Sonic Pi's published theme definitions
(`app/gui/model/sonicpitheme.cpp`, `darkTheme()` / `lightTheme()`,
[sonic-pi-net/sonic-pi](https://github.com/sonic-pi-net/sonic-pi/blob/dev/app/gui/model/sonicpitheme.cpp))
and its official site and tutorial ([sonic-pi.net](https://sonic-pi.net/code.html)).

**Measured** = value read from Sonic Pi's theme source, or — for
typography, radii, button-chip, kicker and shadows — from the published
sonic-pi.net CSS, validated 2026-12-15. **Estimated** = adaptation for
Tidal Studio surfaces Sonic Pi does not have. Every token in
`tokens.json` carries this mark.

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
- **Two typographic voices.** Prose and UI chrome speak system-ui;
  Hack monospace is reserved for code (editor, inline code, log). The
  contrast between the two is the identity — mono everywhere is not
  what sonic-pi.net does (validated against its published CSS).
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

**Contrast note (measured on white):** pink `#ff1493` as text is
3.64:1, string green `#61ce3c` 2.02:1, light-scheme keyword orange
`#ff8c00` 2.33:1. In Tidal Studio use these as fill/signal — and in
code, where the scheme already sets them at editor size — never as
small text in the light scheme. Body text stays foreground.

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

## 3. Typography (measured, sonic-pi.net CSS)

Two voices:

- **Prose / UI (measured):** `system-ui` stack
  (`system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue",
  Arial, sans-serif`). Headings, help, buttons and chrome speak this.
- **Code (measured):** Hack, for editor, inline code and log only.
  Fallbacks: Menlo, Bitstream Vera Sans Mono, monospace. Hack is open
  source (MIT / Bitstream Vera); bundle under its licence or use
  fallbacks.
- **Scale (measured):** 56 / 30 / 22 / 19 / 15 / 13 / 11 px — display,
  h1, h2, h3/lead, body 15, compact UI 13, small 11. Inline code and
  code blocks 13px. **Editor base 18px** with user zoom (Sonic Pi
  ships Size + / Size − controls; keep equivalent zoom). Line height
  1.45 editor, 1.4 UI (estimated).
- **Weight:** regular 400, bold 700 for headings and kicker.
  Hierarchy still comes mostly from colour and position.
- **Kicker (measured component):** eyebrow label above a heading —
  11px, weight 700, uppercase, letter-spacing 0.1em, in the second
  colour (blue role). It is the one letter-spaced uppercase element;
  control labels stay plain words (Run, Stop, Save, Record).

## 4. Spacing, shape, elevation (spacing estimated; cut corners, radii and shadows measured)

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
- Radius (measured, sonic-pi.net CSS): **4 / 8 / 999px**. 4px on
  inputs and small controls; 8px on ordinary chips and on
  dialogs/popovers where not cut; **999px pill is real and specific**
  — toggles, chapter chips and the find bar. 0 on panes, editor, log
  and cut shapes. Pill is not a general card radius.
- Borders: 1px hairlines (`#1e1e1e` outer, `#0d0d0d` internal in dark;
  white button borders in dark scheme are measured and part of the look).
- Shadows (measured): none on surfaces and **none on popovers**.
  The one shadowed element is the video play button; do not spread
  that shadow to overlays or cards.
- Density: compact and information-first. The log and editor are the
  product; chrome stays thin.

## 5. Components

### Transport (Run / Stop / Save / Record)
The loudest element on screen: large pink buttons, white glyph + label,
grouped together, **top-right and bottom-left corners cut at 45°**
(9px cut, §4). In Tidal Studio: Play/Stop and each view's primary
action take the accent fill. Nothing else competes with them.

### Button-chip (secondary controls, measured)
The default button is an **outline chip: 2px border, no fill**.
Pink (accent) fill is reserved for primary and selected. **Hover
tints border and text with the accent; it does not fill.** Pressed
and selected take the solid accent fill with accent-text. Classic
Sonic Pi also colour-codes control groups (pink = play, orange =
editor controls, blue = info/help/preferences); keep that grouping
logic in border/text colour, consistently across views.

### Kicker
Eyebrow above headings: 11px / 700 / uppercase / tracking 0.1em, in
the second colour (blue role). See §3. Use it to label sections
(transport, buffers, log) instead of inventing micro-labels.

### Toggles, chapter chips, find bar
The pill family: 999px radius, 2px outline like the button-chip,
accent fill only when on/selected, hover tints border and text.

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
in surface grey, plain text or kicker (§3), not cards. Sliders: pink handle, grey
track. Scrollbars: dark thumb on ground-colour track, blue on hover.
Menus: surface background, light text, selected item solid pink.
Status bar: ground colour, blue text (dark scheme, measured).
Tooltips: grey fill, white text (dark) / light grey, black text (light).

### Scope / waveform / meters
Trace in accent pink, second channel blue, on black. No grid glow, no
gradient fills: a bright line on black is the whole effect.

### Dialogs and popovers
Surface background, hairline border, 8px radius where not cut, **no
shadow** (measured: popovers are shadowless). Primary button pink
fill; secondary is the outline button-chip, hover tinting border and
text.

## 6. States (measured unless noted)

| State | Treatment |
| --- | --- |
| Hover | Filled controls: fill turns blue (`#4c83ff` dark, `#1e90ff` light). Outline button-chips/toggles: border and text tint accent, **no fill** (measured) |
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
- Keep the two voices: system-ui prose/UI, Hack code only; kicker
  11px/700/uppercase/0.1em in the second colour above headings.
- Keep panes rectangular, flat and hairline-separated; density over air.
- Cut the top-right and bottom-left corners (45°) of primary/chosen
  controls, edge stripe across each cut; square corners elsewhere.
- Pair colour with label or position so meaning survives colour-blindness
  and greyscale (Sonic Pi ships high-contrast and accessible modes;
  a theme that only works in full colour has missed the point).

**Don't**
- No gradients, glows, glass, blur or drop shadows — popovers
  included; the video play button is the only shadow.
- No rounded cards or floating panels. Pill (999px) only where it
  belongs: toggles, chapter chips, find bar.
- No mono chrome and no system-ui code; the two voices stay in
  their lanes. Letter-spaced uppercase only as the kicker.
- No extra accent hues: blue, gold, orange, green and red already have
  jobs; a sixth colour needs a job description first.
- No pink body text or pink-on-grey small text; pink is a fill and a
  signal, body text stays foreground. Same for string green and
  light keyword orange at small sizes (contrast note, §2.1).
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

## 10. Component inventory — objects, animated graphics, window chrome

Inventoried 2026-12-15 from Sonic Pi's published GUI/web source
(`app/gui/widgets/`, `app/web/app/src/` — `scope.js`, `spectrum.js`,
`levels.js`, `icons.js`, `index.html`, `style.css`) in
[sonic-pi-net/sonic-pi](https://github.com/sonic-pi-net/sonic-pi).
**Measured** = read from that source; **estimated** = adaptation.
No Sonic Pi icons or assets are reproduced: glyphs below are described
by shape and drawn generically (outline stroke icons, 24px viewBox,
2px round stroke in the web app — measured).

### 10.1 Toolbar / transport objects (measured)

One toolbar row of icon buttons (24px glyphs): **Run** (play triangle),
**Stop** (square), **Record** (circle; while recording the glyph blinks
accent at 1s steps, steady under reduced-motion), **Load**, **Save and
Share**, **Code Size − / +**, **Scope** toggle, **Info**, **Help**,
**Preferences**, **Full Screen (zen)**. States: hover colours the glyph
with the hover colour; pressed scales the button to 0.9; disabled is
35% opacity; toggles that are on (scope/info/help/prefs/zen) fill the
glyph with the accent; Run flashes its glyph for 420ms on each run.
Run/Stop/Record are the loud group (§5); the rest stay quiet outline
glyphs in foreground colour. Tooltips carry title + description.

### 10.2 Metro, tempo and beat (measured)

- **BPM scrubber**: the Link tempo as an editable number — drag or
  scroll to scrub, double-click resets to 60; flashes a cue on change.
- **Tap tempo** button: click repeatedly to the beat; the button
  flashes ~100ms per tap/beat.
- **Link toggle**: Ableton Link on/off with a visibility state
  (local machine only vs local network), glyph contrasted against its
  fill when on.
- **Beat indicator**: the tap/metro flash is the beat light — accent
  fill on the beat, off between beats; in Tidal Studio terms a small
  dot/chip pulsing once per beat, bar accent stronger (estimated).
- **Time warp** edit and a chevron expander for the warp row.

### 10.3 Animated graphics

**Scope / oscilloscope (measured).** Three views, as native: mono
wave, stereo (both channels), and Lissajous (left across, right up).
Window 2048 frames (~43ms at 48kHz), redrawn every frame. Trace 2px
with a glow pass (wider, translucent strokes under the line) and a
trail: each paint washes the last with the background, so the trace
fades behind itself (trail preference, default keep ~75%). Colours are
the theme's Scope / Scope_2 (accent / blue role in dark and light;
per scheme in §9) on the pane background. Pausing freezes the last
frame. Silence draws a flat centre line. No grid glow, no gradient
fill — bright line, glow, trail, black.

**Spectrum / EQ bars (measured).** Native's spectrum panel: FFT of
4096 frames, bins grouped into log-spaced buckets from 30Hz to 20kHz
(one bucket per 4px of panel width, 4–256 buckets), power in dB over a
70dB range. Left channel bars rise above the centre line, right
channel hangs below it; 1px gap either side of each bar. A 1px peak
mark stands at each bucket's peak while it is above the bar. Ballistics:
bar rises eased (63% in ~50ms), falls 60dB/s; peak holds 0.5s then
falls 45dB/s; the background wash fades fallen heights above the bars
(native washes 70/255 per ~30fps tick). Frequency ticks 100 / 1k / 10k
labelled along the foot in 9px mono. Bar colour = Scope colour per
channel, peak mark lighter (estimated tint).

**Level / volume meters (measured).** Two rows of lit cells, one per
channel, following the mix peak: cell 3px wide, 1.5px gap, unlit cells
at 18% opacity. Scale −60..0dBFS with 0dB at 78% of the run ("the
wall"); the top 18dB gets 55% of the travel. Peak rises instantly,
falls 26dB/s. Past the wall the run continues in the **hot accent**
only by how hard the limiter is cutting (up to +12dB over) — hot means
limiting, never merely loud. Level colour is Scope_2 (second scope
colour); hot colour is the accent. The **volume fader rides on the
meter's own scale**: a fader bar at the ceiling position, dragged
horizontally; cells just short of it light hot while limiting. Under
the spectrum panel, per-channel RMS segment meters use the bars'
ballistics over 60dB.

**Loop scopes / cards (measured).** Small per-loop/card scopes mirror
the main scope, with a "heard" state (silent loops stay flat/dim).
Code cards, error cards (red/white inversion, close X, code line) and
theme cards reuse the cut-corner shape (§4).

**Piano roll / note keyboard (measured presence).** Note keyboard in
completion (one octave, chevrons for octave shift, circle-plus/minus
24px round glyph buttons) and a piano-roll view for synth cards;
keys in foreground/surface steps, active notes accent (estimated).

### 10.4 Controls: knobs, sliders, dials (measured)

- **Arc dial / knob**: palette-driven arc track + value arc in the
  highlight (accent) colour, numeric value in the centre (type-scale
  role, optional suffix like °). Dragging is relative — the click
  anchors and turning nudges, the value never jumps to the clicked
  angle; double-click the centre to type an exact value; arrow keys
  work. Used for volume and hue in preferences; synth knobs follow
  the same anatomy (note / release / amp core line per synth).
- **Sliders**: accent handle, grey track (§5); mixer/track sliders
  and the volume fader-on-meter (§10.3) are the same family.
- **Toggles**: pill (§5), accent fill when on.
- **Segmented control**: tray cut 8px, chosen button cut 6px with
  accent fill; focus underlined (§4).

### 10.5 Panels, lists, dialogs (measured)

Buffer tabs (§5), log + cues panes with a draggable divider, help /
docs pane (info tabs, chapter chips), preferences/settings pane,
tracks/mixer panel, metrics panel (label + value rows, mono),
sets view, share panel, quickstart/tutorial pane, completion popup
(with note keyboard), find bar (pill; Aa case toggle, chevron
prev/next, X close, soft square hover highlight, muted Aa/X),
tooltips, toast (cut 7px), dialogs (cut 12px, close button cut 7px,
30px, 1.5px edge, hover accent tint), error strip/pane, status bar
(blue text in dark), splash/welcome. Lists: active item cut 9px with
accent fill. Scrollbars thin, thumb dark, blue on hover.

### 10.6 Window and panel chrome icons (measured shapes)

Sonic Pi does not draw its own OS window buttons in the desktop app
(the OS does); its chrome icons are in-app, outline glyphs on a 24px
grid, 2px round stroke, foreground colour, hover = hover colour,
pressed = scale 0.9, on/active = accent fill:

| Icon | Shape (described, drawn generically) | Where |
| --- | --- | --- |
| Maximize | four corner brackets pointing out | card out to fill its pane |
| Minimize / restore | four corner brackets pointing in | card back to its place |
| Full screen (zen) | expand glyph, swaps to un-zen glyph when on | toolbar toggle |
| Close | X, two diagonal strokes | dialogs (cut 7px button), error pane, find bar |
| Hide bar | chevron-up; rotates 180° when folded | site bar, 30px button, 18px glyph |
| Collapse / expand panel | chevron on the divider grip (16px, pointing the way the panel goes; down = put away, up = bring back) | side column, drawer/help divider |
| Resize divider | 1px hairline, col/row-resize cursor, hover fills accent; grip chevron sits on it | panel, scope, log/cues, drawer splitters |
| Scope resize | tap scope to toggle half/full height | scope container |
| Panel full size | chevron-up beside drawer grip; down steps back | help panel |
| Zoom in/out | circle-plus / circle-minus, 24px | code size, piano octave |
| More / expand row | chevron-down, rotates 180° when open | time warp row |
| Drag grip | diagonal dotted grip | cards/lists reordering |

Cut corners apply to dialog close and toast (7px) and dialogs/theme
menu (12px); toolbar glyph buttons and chevron grips are uncut.
For Tidal Studio window chrome (if it ever draws its own): minimize =
dash, maximize = square, restore = overlapping squares, close = X,
same 24px/2px outline language, hover tint, close hover accent/red
(estimated — Sonic Pi leaves OS chrome to the OS).
