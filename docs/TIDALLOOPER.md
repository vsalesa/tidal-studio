# TidalLooper — live sampling in SuperDirt

> For Claude working in this repo: what TidalLooper is, how it works, and how it fits Tidal Studio. Read this before suggesting live sampling or loop recording as a feature.

## What it is

[TidalLooper](https://github.com/thgrund/tidal-looper) is a looper for [SuperDirt](https://github.com/musikinformatik/SuperDirt) that brings live sampling to [TidalCycles](https://github.com/tidalcycles/Tidal). You record audio (from an input or from an orbit's output) into a buffer and play it back as a Tidal pattern, in time with the cycle.

- **Install:** as a SuperCollider Quark, manually for now: download the repository, then in SuperCollider `Language → Quarks → Install a folder`. No releases yet.
- **Licence:** check the repo (see `LICENSE` there) before reusing any of its code in Tidal Studio.

## How to use it

Start SuperDirt, then initialise the looper (it can also go in the SuperCollider startup script, so it is there after every server start):

```supercollider
~dirt = SuperDirt(2, s);
~looper = TidalLooper(~dirt);
```

Parameters can be adjusted live, e.g. `~looper.pLevel = 0.8;` (playback level), `~looper.rLevel = 2.5;` (record level), `~looper.linput = 15;` (input port), `~looper.lname = "mybuffer";` (sample bank name).

In Tidal, first run once:

```haskell
linput = pI "linput"
lname = pS "lname"
recordSource = pS "recordSource"
```

By default 8 buffers are created, accessible as sample bank `loop` with `n` 0–7.

## Recording and playing back

```haskell
once $ s "looper"              -- record one cycle into buffer 0 (input port 0)
d1 $ s "loop"                  -- play buffer 0 back
d1 $ slow 2 $ s "loop"         -- play it back over two cycles
d1 $ s "looper" # n "<0 1 2 3 4 5 6 7>"   -- record across buffers in turn
d2 $ s "loop" # n "[0,1,2,3,4,5,6,7]"   -- play all buffers
once $ s "freeLoops"           -- reset all loop buffers
once $ s "persistLoops" # lname "bubu"  -- keep a bank's buffers
```

Name a bank with `lname`: `once $ s "looper" # lname "bubu"` records into bank `bubu`, played back with `d1 $ s "bubu"`.

## Overdub and sources

- **`olooper` (overdub):** each recording mixes onto the existing buffer, adding layers without replacing the loop. That is the overdub mode: record a layer, keep it, record the next on top.
- **Sources:** `recordSource "in"` records from the sound card input port (`linput`); `recordSource "out"` records an orbit's synth bus — switch orbits with `orbit` (orbit 1 == `d2`). So you can resample what a pattern just played: `d1 $ s "looper" # recordSource "out" # orbit 1` while `d2` plays.
- **Tip from the author:** use `qtrigger 1` so recording starts at the beginning of the pattern; combine with `seqP`, `seqPLoop` or `wait` if needed. To have more samples under one name, adjust `numBuffers` in `Looper.scd`.

## How it connects to Tidal Studio

Tidal Studio already runs SuperDirt on the Mac, so TidalLooper fits the same flow with no browser engine involved — it is the native counterpart to browser-side ideas like mcp-music-studio. It is the missing piece for live sampling inside a Tidal Studio song:

- **Resample your own patterns:** record an orbit's output into a buffer and play it back mangled (`slow`, `rev`, `chop`, `striate`) while the original keeps playing.
- **Layer live input:** a microphone or instrument in through `recordSource "in"`, overdubbed with `olooper` into a growing loop.
- **What it is not:** it does not transcribe, detect pitch, or write code. For song-to-code, see [Toaster](TOASTER.md); for browser-side live coding, see the mcp-music-studio notes. TidalLooper records audio; Toaster writes Strudel code.

## Limits to keep in mind

- Manual Quark install only; no releases yet, and the API may change.
- 8 buffers per bank by default; more need a change to `Looper.scd`.
- Recording length equals the length of the events; timing depends on triggering the record from the start of a pattern (`qtrigger 1`).
- It lives in SuperCollider/SuperDirt, not in the Tidal Studio app itself: adopting it means wiring it into the SuperDirt startup the app already manages (`supercollider/` in this repo).
