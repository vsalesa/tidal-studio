# Sonic Pi — the reference for live coding in education

> For Claude working in this repo: what Sonic Pi is, how it differs from Tidal Studio, and which of its ideas are worth borrowing. Read this before proposing features that Sonic Pi already solved, or before copying anything from it. Checked 2026-12-15.

## What it is

[Sonic Pi](https://sonic-pi.net/code.html) is a free live-coding instrument created by Sam Aaron at the University of Cambridge with the Raspberry Pi Foundation. It was built to teach programming and music in schools and is also used in performance and algoraves. You play it by writing a Ruby-like DSL — `live_loop`, `play`, `sample`, `with_fx` — and re-running the code while it sounds, without stopping the music.

- **State:** v5.0.0 "SuperSonic", with a new audio engine replacing SuperCollider's `scsynth`, able to switch device, sample rate and buffer live. Repo [sonic-pi-net/sonic-pi](https://github.com/sonic-pi-net/sonic-pi), ~12,300 stars, 200+ contributors since 2012, active in December 2026.
- **Forms:** desktop app (Windows/macOS/Linux), a **web version with no install**, and a **paid VST3/Audio Unit plugin** for DAWs such as Ableton or Logic.
- **Licence, by layer:** app MIT; web and plugin AGPL-3.0; samples CC0; documentation CC BY-SA 4.0; engine GPL/AGPL. Ideas are free; copying tutorials or components means complying with those licences. Borrow the design, not the code.

## How it differs from Tidal Studio

|  | Sonic Pi | Tidal Studio |
| --- | --- | --- |
| Purpose | Live-coding instrument: compose, perform, learn to program | Learn music and TidalCycles by building your song |
| Audience | School pupils, beginners, algorave performers | Beginner with no music or programming, guided |
| Language | Imperative Ruby-like DSL: loops, `sleep`, threads, `cue`/`sync` | TidalCycles: declarative patterns, Haskell mini-notation |
| Engine | SuperSonic, derived from SuperCollider, built in | SuperDirt/SuperCollider on your machine |
| AI / teacher | No teacher; polished built-in tutorial and examples | Maestro built in, with memory, specialists, audible options, blind A/B |
| Teaching | Progressive in-app tutorial, designed for the classroom; screen-reader accessibility in v5 | 15 genre courses, score, explanation of the musical and code *why* |
| Live editing | Re-run a `live_loop` without stopping; deterministic timing, reproducible random seed | Blocks, live highlighting, control cards, mix, timeline, arrangement |
| Sounds | 60+ synths, bundled CC0 samples, 40 FX; drag in your own samples | Library of 600+ instruments, samples and long loops |
| MIDI / connection | Well-timed MIDI and OSC both ways, Ableton Link, multichannel audio, gamepad | MIDI both ways, generate from your MIDI, real drummers (Groove MIDI) |
| Platform | Windows/macOS/Linux app, web with no install, paid DAW plugin | Mac/Windows/Linux installers, auto-update, presentation web |
| Licence | Layered: MIT / AGPL-3.0 / CC0 / CC BY-SA 4.0 / GPL | AGPL-3.0 |
| Maturity | Since 2012, huge community, consolidated school use | Since 2026-11-20, 74 releases, v0.38.1, fast pace |

## Verdict

**Adjacent competitor and, above all, a reference to study.** Both are "music as code for learning", but the centre differs: Sonic Pi teaches programming by making music, with a self-sufficient, error-tolerant instrument; Tidal Studio teaches music and TidalCycles with an AI teacher that adapts the path. Sonic Pi wins on maturity, community, zero friction (web, no install), professional connectivity (Link, OSC, DAW plugin) and classroom/accessibility design. Tidal Studio wins on personalised pedagogy: Maestro, Latin genre courses with tradition, score, Groove MIDI, and a much larger instrument library; and Tidal's mini-notation expresses complex rhythmic patterns in less code than imperative Ruby loops.

## Ideas worth borrowing (design, not code)

In rough order of value for Tidal Studio:

1. **Live error tolerance:** a code error never stops the music that is playing. Sonic Pi guarantees this by design; it is the single most classroom- and stage-proof idea here.
2. **Progressive in-app tutorial** with runnable examples per concept, as a complement to Maestro rather than a replacement.
3. **No-install web trial** for first contact, even if limited — their biggest funnel advantage.
4. **Ableton Link and OSC** to play with others and with visuals.
5. **Reproducible random seed** and a `cue`/`sync`-style concept for explaining track synchronisation.
6. **Accessibility:** screen reader and keyboard navigation in the editor.
7. **DAW plugin** as a future distribution and income route, as their paid plugin shows.

## Links

- [sonic-pi.net](https://sonic-pi.net/code.html)
- [Official tutorial](https://sonic-pi.net/tutorial-02.html)
- [DAW plugin](https://sonic-pi.net/plugin.html)
- [Layered licence](https://github.com/sonic-pi-net/sonic-pi/blob/dev/LICENSE.md)
