# Toaster — hear a song, get its Strudel code

> For Claude working in this repo: what Toaster is, what it gives you, and how it connects to Tidal Studio. Read this before suggesting Toaster as a way to transcribe or start a song.

## What it is

[Toaster](https://github.com/StopBanning/toaster) is a music visualizer that listens to whatever is playing on a Mac or PC (Spotify, YouTube, anything) and writes it out live as [Strudel](https://strudel.cc) code, line by line, in front of you. It is "Toaster Strudel".

- **Try it in the browser:** [toaster.locust.lol](https://toaster.locust.lol) (press *hear it on a demo song*: no mic, no account).
- **Apps:** Windows 10/11 and macOS 13+, from the [Releases](https://github.com/StopBanning/toaster/releases) page. The Mac app is not signed by Apple: first run needs System Settings → Privacy & Security → Open Anyway, plus permission to record system audio.
- **Licence:** check the repo (see `LICENSE` there) before reusing any of its code in Tidal Studio.

## How it works

Toaster listens to the computer's audio output and picks the song apart by ear, the way a drummer would: a low thump is the kick, a snap is the clap, a tick is the hi-hat. From where the hits land it finds the tempo and the bar lines; from the low notes and the harmony it works out the bass line, the chords and the key. Everything it is sure of gets typed in as a line of Strudel code that lights up as it plays, and it keeps rewriting as the song moves.

- **The live listening uses no AI, just signal processing.** It is a live sketch of the song, not a perfect copy.
- **Stem separation is the exception:** in the app, pressing **X** takes the song apart on your own computer with Meta's open-source Demucs model (drums, bass, voice and the rest) and saves it as code that plays the song's own sounds. The drums and bass are written out as notes (the bass is the roughest part); voice and keys are the record's own pieces, replayed.

## What you get out of it

- **Real Strudel code, one line per part**, typed the way a live coder performs it. In the app, **Shift+O** opens the live code in strudel.cc, ready to play and change; **O** (or ▶ play code on the website) does the same after rebuilding from stems if needed.
- **A starting point, not a transcription.** The bass line is the roughest part; treat the output as a sketch to correct by ear, not as the song.

## How it connects to Tidal Studio

Tidal Studio teaches and plays **TidalCycles**; Toaster writes **Strudel**, the JavaScript version of TidalCycles. The mini-notation is close (same cycle/pattern ideas, `s()`, `note()`, `gain()`, `room()`), so a Toaster sketch translates to a Tidal song with the same kind of work as the `mcp-music-studio` translations:

- **Patterns translate; sounds do not.** Strudel plays GM instruments and VCSL samples in the browser; Tidal Studio plays SuperDirt with its own samples on the Mac. Expect the same sketch to sound different in each engine — check the groove first with few layers, then add the rest.
- **Tempo is the same maths:** `cps = bpm / 60 / 4`, in both.
- **Use it to start a song:** play a song you like, let Toaster sketch it, open the code in strudel.cc, and rebuild the parts you want in Tidal Studio with your own sounds. Or use it as a listening exercise: hear what it catches (kick, bass, chords, key) and compare with what you hear.

## Keys worth knowing

| Key | Does |
| --- | --- |
| S | audio source: system audio, demo beat, file, input, radio |
| V | background scenes and worlds |
| O | open the code in strudel.cc |
| Shift+O | open the live code in strudel.cc |
| X | rebuild the song from its own sounds (Demucs stems, app only) |
| ? | lists every key; Ctrl+K finds any command |

Full detail: [docs/keys-and-looks.md](https://github.com/StopBanning/toaster/blob/main/docs/keys-and-looks.md) in the Toaster repo.

## Limits to keep in mind

- Live sketch, not a perfect copy; the bass is the roughest part.
- The browser version hears a tab's sound, the mic, an audio file or a radio stream; only the installed app hears anything playing on the computer.
- The Mac app needs system-audio permission and is unsigned (Open Anyway on first run).
- Toaster's visuals (scenes, worlds, camera, hand tracking) are its own thing and have nothing to do with Tidal Studio; only the Strudel code it writes is relevant here.
