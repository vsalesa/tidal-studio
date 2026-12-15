![Tidal Studio](tidal-studio.gif)

# Tidal Studio · learn music with your teacher

[![Latest release](https://img.shields.io/github/v/release/vsalesa/tidal-studio)](https://github.com/vsalesa/tidal-studio/releases/latest)

**English** · [Español](README.es.md) · [Website](https://vsalesa.github.io/tidal-studio/) · [Roadmap](ROADMAP.md)

A platform to **learn music and [TidalCycles](https://tidalcycles.org) at the same time**, building your own song live
with an AI teacher ("Maestro") who supports you at every step, even if you know nothing about music or programming.

**Website: [vsalesa.github.io/tidal-studio](https://vsalesa.github.io/tidal-studio/)** (overview, screenshots and install steps).

**Latest version: 0.38.4** · [download for Mac, Windows or Linux](#a-real-app-on-your-computer) · [what's new](#whats-new-version-by-version) · [all releases](https://github.com/vsalesa/tidal-studio/releases)

![Tidal Studio](docs/screenshots/studio.png)

**Contents:** [Start a song](#start-a-song) · [Genre courses](#genre-courses) · [Maestro, your teacher](#maestro-your-teacher) · [Maestro's options](#hear-maestros-options-and-pick-one) ·
[Help with your code](#help-with-your-code-and-code-palette) · [Blocks and live highlighting](#blocks-view-and-live-highlighting) ·
[Controls in the chat](#controls-and-cards-in-the-chat) · [Mix](#mix-tab) · [Timeline](#timeline-when-each-sound-plays) · [Arrangement](#arrangement) ·
[Undo and a tidy chat](#undo-history-and-a-tidy-chat) · [Instruments](#instruments) · [One library for every sound](#one-library-for-every-sound) · [Replace a sound](#replace-a-sound-by-selecting-its-name) · [Sample library](#sample-library) · [Maestro downloads sounds](#maestro-downloads-the-sounds-it-needs) · [Long loops](#long-loops-a-library-that-knows-what-to-do-with-them) ·
[Skills and plugins](#skills-and-plugins) · [How Maestro decides](#how-maestro-decides-and-its-reasoning) ·
[AI detection and Diagnostics](#connect-your-ai-with-automatic-detection-and-diagnostics) · [Native app](#a-real-app-on-your-computer) · [Tutorial](#interactive-tutorial) · [Open and save files](#open-and-save-tidal-files) · [Songs in tabs](#several-songs-open-at-once-in-tabs) · [Import a song](#import-a-song-as-a-starting-point) · [Generate from my MIDI](#generate-from-your-midi-in-any-style) · [MIDI both ways](#your-keyboard-both-ways-the-song-plays-on-your-piano) · [Audio that recovers](#plug-in-unplug-the-audio-recovers) · [Save and share](#save-export-and-share) ·
[What's new](#whats-new-version-by-version) · [Installation](#installation-once)

## What you can do

### Start a song

**New project: blank, with a wizard or with a brainstorm.** Your current project is saved automatically in My projects.

![New project](docs/screenshots/new-project.png)

The **wizard** lets you pick style, tempo, beat, bass, chords, melody, texture, effects and structure by clicking options
(the ones recommended for your style are marked «fits») and you hear it live while you choose. It ends with a summary
where every line of code is explained.

| 1. Style | 2. Tempo |
|---|---|
| ![Choose style](docs/screenshots/wizard-1-style.png) | ![Choose tempo](docs/screenshots/wizard-2-tempo.png) |
| **3. Beat (up to 3 layers)** | **4. Bass, chords, melody and texture** |
| ![Choose beat](docs/screenshots/wizard-3-beat.png) | ![Choose chords](docs/screenshots/wizard-4-chords.png) |
| **5. Effects** | **6. Structure over time** |
| ![Choose effects](docs/screenshots/wizard-5-effects.png) | ![Choose structure](docs/screenshots/wizard-6-structure.png) |
| **7. Summary with all the code explained** | |
| ![Summary](docs/screenshots/wizard-7-summary.png) | |

The **brainstorm** asks open questions (what do you want to feel? what place do you imagine? how does the energy
change?…) with clickable examples, and ends in a **plan for your song**: style, tempo, sections and concrete changes to try.

| Questions with examples | Your song plan |
|---|---|
| ![Brainstorm question](docs/screenshots/brainstorm-question.png) | ![Song plan](docs/screenshots/brainstorm-plan.png) |

### Genre courses

**Build a song from scratch.** Fifteen courses (merengue, salsa, cumbia, reggaeton, bossa nova, jazz, funk, house, techno,
drum & bass, lo-fi, reggae & dub, boom bap, afrobeat, bachata), each one a full production class: the signature rhythm (güira and tambora, clave and tumbao, dembow,
two-step…), then bass, harmony, melody, arrangement and mix. Every step adds tracks that already sound good, Maestro
explains the musical *why* and the code piece by piece, and gives you a challenge. See [docs/COURSES.md](docs/COURSES.md)
for the full list and sources.

| Pick a genre | Each step: why it sounds like that, the code, and Maestro explaining |
|---|---|
| ![Genre courses](docs/screenshots/courses.png) | ![Course step](docs/screenshots/course-step.png) |
| **Arrangement step: intro, band, mambo** | **Mix step and course complete** |
| ![Course arrangement](docs/screenshots/course-arrangement.png) | ![Course complete](docs/screenshots/course-complete.png) |

**Latin courses that follow your composition plugin.** Merengue, salsa, cumbia, reggaeton and bossa nova follow the Latin
style skills of the [music-composition plugin](https://github.com/vsalesa/music-composition-skills): each course names
the tradition it plays (for example 1970s New York salsa dura on a 2-3 son clave), each step shows «What the skill says»,
and Maestro loads that skill when you ask about the step. The parts are played by real instruments from the library
(güiro, congas, bongos, claves, upright bass, trombones, accordion, nylon guitar, flute…), which download by themselves
when you start the course.

| Each Latin course names its tradition and its skill | The tradition and the artist lens, before the first step |
|---|---|
| ![Latin courses](docs/screenshots/courses-latin.png) | ![Course tradition](docs/screenshots/course-tradition.png) |
| **«What the skill says» on every step, played by real instruments** | |
| ![Course step with the skill's rule](docs/screenshots/course-skill-step.png) | |

**Hear a real drummer play the style.** Twelve courses (merengue, salsa, reggaeton, bossa nova, jazz, funk, house,
drum & bass, lo-fi, reggae, boom bap and afrobeat) come with a real performance in MIDI from the [Groove MIDI Dataset](https://magenta.tensorflow.org/datasets/groove)
(Google Magenta, CC BY 4.0): professional drummers recorded playing Dominican merengue, reggaeton, bossa nova, Cuban
songo, swing, funk, disco, breakbeat and hip hop. The first time you press **Listen** the studio downloads the MIDI pack
(3 MB) and turns four bars into Tidal tracks that keep what makes it human: the strength of every hit (`# gain`) and how
early or late it lands (`# nudge`, in seconds), on a triplet grid for swing. The merengue drummer plays the course's wood
block and congas, the reggaeton one an 808 kick. Each course explains what to listen for, and **Add it to my song** puts
the drummer on tracks d9 to d12 so you can mute yours and compare. The reggaeton course now accents its hi-hats and pushes
its dembow the way this drummer does. Cumbia and techno have no openly licensed MIDI yet, so they keep their written patterns.

| The courses that have a real drummer say so | What to listen for, with Listen and Add it to my song |
|---|---|
| ![Courses with a real drummer](docs/screenshots/courses-real-drummer.png) | ![Real drummer in a course](docs/screenshots/course-real-drummer.png) |
| **The drummer in your song: every hit's strength and timing as code** | |
| ![Real drummer in the song](docs/screenshots/real-drummer-in-song.png) | |

**Styles learned from real songs, not just written rules.** Written style rules alone didn't make the Latin courses sound
right, so the studio now also learns from real music. `tools/learn_style.py` measured 31 Latin songs in MIDI (3 merengue,
7 salsa, 9 cumbia, 12 bossa nova, from the Lakh MIDI Dataset and PDMX) on a grid of 16 sixteenths per bar:
when the bass, piano, guitar and horns play, which chord note the bass picks at each spot, what every percussion
instrument does, and the chord progressions that repeat. Only these statistics are kept
(`server/data/style_profiles.json`). No song is copied or included. Maestro reads the profile of the course's genre
(or your project's style), so its parts follow how real songs are played. The merengue course was rewritten from the data:
the bass plays on 1, the «and» of 2, 3, 4 and the «and» of 4, the piano never stops on eighth notes with sixteenth
pickups, and the tambora's low tone falls on the «and» of 2 and 4. The salsa, cumbia and bossa bass lines already
matched what the songs do. To teach it a genre from your own MIDI files:
`python3 tools/learn_style.py merengue ~/my-midi/merengue/`.

**Your own example.** Each course has **Load my example MIDI**: load a song of that style that you own or bought,
listen to four bars with all its instruments, and Maestro compares each step with it.

| Your example in the course, next to the real drummer | |
|---|---|
| ![Your example](docs/screenshots/course-my-example.png) | |

### Four new genres, cumbia variants and the song's form

**Fifteen courses now.** Four new ones:

- **Reggae & dub** (Jamaica): the one drop, the bass that leads, the off-beat skank, the bubble organ and a dub step
  with echo throws.
- **Boom bap hip hop** (New York): MPC swing, jazz chords chopped like a sample and an upright bass that follows the kick.
- **Afrobeat** (Lagos): Tony Allen's drums, bell and shekere, a repeating bass, two interlocking guitars and unison horns.
- **Bachata** (Dominican Republic): güira, bongo, a syncopated bass, the second guitar and the requinto. It is marked
  **beta** because the library's guitar hasn't been checked by ear yet. If you don't like it, choose another one by ear.

Reggae, boom bap and afrobeat each come with a real drummer from the Groove MIDI Dataset. The four new genres also work
with **Another version** and with **Generate from your MIDI**.

![The four new courses](docs/screenshots/new-courses.png)

**Cumbia: choose the branch before the rhythm.** The cumbia course starts by asking which cumbia you want:

- **Colombian (coastal)**: guacharaca and maracas, llamador, tambor alegre, tambora, orchestra horns and a millo flute.
- **Sonidera (Mexico)**: the course as it was.
- **Villera (Argentina)**: timbales with fills and a synth keyboard.
- **Chicha (Peru)**: rock organ and an electric guitar with tremolo playing an Andean pentatonic melody.

Each variant changes the tempo, the tradition and the steps that differ. Maestro is told which one you picked.

![Choose the cumbia variant before the rhythm](docs/screenshots/cumbia-variants.png)

**Every course, a step up:**

- **The song's form goes into the score.** Each course has its sections (intro, verse, mambo, dub…). Its melody, chords
  and bass tracks go into the score as you add them, in the course's key. The Score dialog shows the form, and the
  `.musicxml` carries it as rehearsal marks that MuseScore shows.
- **Choose a sound by ear inside the course.** Every track already in your song has **Choose the sound by ear**. It
  opens the four-way comparison from [the Sound Lab](#sound-lab-sounds-that-learn), and what you pick is learned for
  that genre.
- **A warning when a sound doesn't play yet.** It lists which sounds are downloading (freely licensed, with
  **Download now**), which are still loading, and which aren't available at all.

| The course's form in the score | Choose a sound by ear inside the course |
|---|---|
| ![The course form in the score](docs/screenshots/course-score.png) | ![Choose the sound by ear in a course](docs/screenshots/course-sound-by-ear.png) |

### Maestro remembers you: memory, your styles and musical cases

**Memory with scopes.** Maestro remembers what you tell it and what you choose, for **this song**, **this course**,
**the genre** or **always**. Before answering it reads only what applies to what you're doing, the most specific
first. Open it with the brain button.

- **Say it in the chat**: «remember that in house I prefer claps with a short room». A pure «remember that…» is
  answered without AI. Phrases like «never…», «I prefer…» or «I don't like…» are noted too.
- **Learned from your ear**: when you pick the same sound by ear 3 times or more for the same role and genre (Sound
  Lab, courses, the replace card), it becomes a memory of that genre.
- **A validation layer**: very clear memories (an explicit «remember…», or 3+ picks with no other favourite) are
  approved by themselves. Doubtful ones wait in the **Inbox**: a preference said in passing, something that
  contradicts another memory, or a tempo far from the genre's. Maestro doesn't use them until you approve them.
- **A log you can undo**: everything added, changed or deleted, and who did it (you, Maestro or automatic). Each line
  has **Undo**.

| What Maestro remembers, by scope | The inbox: what isn't clear waits for you |
|---|---|
| ![Memory by scope](docs/screenshots/memory.png) | ![Memory inbox with the reasons](docs/screenshots/memory-inbox.png) |

| «Remember that…» in the chat, without AI | The log: every change can be undone |
|---|---|
| ![Remember that in the chat](docs/screenshots/memory-chat.png) | ![Memory log with Undo](docs/screenshots/memory-log.png) |

**My styles.** Save a song as a style: its groove (the rhythm tracks as they are), roles, instruments, effects and
tempo. **Not its notes**, so you can make new songs with your touch without repeating yourself. Three ways to use one
(also from **New project → From one of my styles**):

- **Inspiration**: Maestro writes a new song with the same relations (groove, roles, instruments, tempo) and new
  material.
- **Transformation**: the groove stays and bass, chords and melody are written again in another key, tempo or set of
  instruments, with the studio's generator and no AI. **Listen** before you use it, and ask for **Another version**.
- **Literal copy**: the tracks as they are, with their notes. Only when you pick it, and it goes in the log.

**Share styles through GitHub**: **Share** uploads the style to `styles/` in your repository and copies a link.
Anyone can paste it in **Import from a link** (`user/repo`, a `.json` link or a `raw` link). Shared styles never
carry your notes.

| My styles | Transform a style: another key and tempo, listen first |
|---|---|
| ![My styles](docs/screenshots/my-styles.png) | ![Transform a style](docs/screenshots/style-transform.png) |

**Save Maestro's options as styles.** Every option card has **Save as a style**, also the ones you didn't pick. You
can ask in the chat too: «save the other three as styles», «save A and C as styles», «save all of them», «save this
song as a style». When it's clear which ones, the studio saves them right away without AI; if not, Maestro asks. The
confirmation under the reply is written by the app with what was really saved, so Maestro can never say «saved» when
nothing was. Saved cards show **In My styles**.

| Ask in the chat: saved for real, with the names | Each card says it's in My styles |
|---|---|
| ![Save the other three as styles](docs/screenshots/styles-from-options.png) | ![Options marked In My styles](docs/screenshots/styles-on-cards.png) |

**Musical cases.** A case is a problem you solved: the code before and after and why you accepted it. When you pick
one of Maestro's options, **Save as a case** appears. When you later ask for something similar, Maestro reads your
closest cases and solves it your way.

![Musical cases](docs/screenshots/musical-cases.png)

**Sync with GitHub: move to another computer or share with someone** (0.19). With GitHub connected, approved
memories, your styles and your cases are kept in `tidal-studio/` in your repository, and the sync goes **both ways**:

- **New computer.** Install Tidal Studio, connect the same GitHub repository and everything comes back by itself a few
  seconds after starting. Nothing is lost if you had already added something on the new computer: both are merged.
- **Deletions travel.** What you delete (or discard to the inbox) here is deleted on GitHub, and what you deleted on
  another computer is deleted here. Every change brought from GitHub goes in the Log, so it can be undone.
- **You see where each thing is.** Each memory, style and case shows **on GitHub**, **change not uploaded** or **only
  here**. **Compare with GitHub** lists what would be uploaded, brought or deleted before touching anything. If both
  computers changed the same thing, this computer wins.
- **If it fails, it retries** after 1, 5, 15 and 30 minutes, and says when.
- **Someone else's memory.** In Memory → Settings paste the link to their repository (`user/repo`). Their memories land
  in **your inbox** so you choose which ones you want, their cases in Cases and their styles in My styles (the notes of
  their songs don't travel). To share yours, give them your repository's link: it must be public, or give them access.

The inbox, votes and audio never go to GitHub. You can turn the sync off.

| On a new computer everything comes back | Compare with GitHub | Someone else's memory, to your inbox |
|---|---|---|
| ![Memory restored on a new computer](docs/screenshots/memory-restored.png) | ![Compare with GitHub](docs/screenshots/sync-compare.png) | ![Someone else's memory in the inbox](docs/screenshots/memory-shared.png) |

**Storage panel** (Settings → Storage, or Memory → Settings). It shows what takes space on your computer and what
happens if you delete it:

- **Rebuilds itself**: the cache and the song index.
- **Downloads or analyses again**: library instruments, downloaded sounds, the real drummers, separated stems and
  audio models.
- **Turns a feature off**: CLaMP 3 and the audio tools.
- **Yours**: can't be recovered, so it is deleted one by one.

It also marks what SuperDirt loads at start, so you know what speeds up starting. Your learning (votes, picks, memory)
isn't deleted from here. Nothing is deleted on its own.

![Storage panel](docs/screenshots/storage.png)

### Maestro, your teacher

- **Maestro guides you** step by step: style, beat, tempo, bass, chords, melody, effects, and when each thing changes.
- **It explains the code**: an «Explain» button on every track and «Explain all the code». Every change comes with a
  piece-by-piece explanation and, sometimes, a small **challenge** so you edit it yourself.
- **It suggests ideas like a producer**: «I'd add claps on 2 and 4… try it and see what you think». Each idea teaches a
  musical concept (backbeat, contrast, call and response, major and minor…). Press **Try**, listen and decide:
  **Keep it** or **Undo**.
- **Pre-listen**: a «Listen» button on every idea and recipe plays it for a few bars and then returns to your version.
- **Style recipes**: «Want it to sound like jazz?» (also Latin, techno, lo-fi, ambient). It transforms your song and
  shows you **how it did it**: the code before and after, with what's new highlighted and explained.

![Jazz recipe: before and after, explained](docs/screenshots/recipe-jazz.png)

### Hear Maestro's options and pick one

Ask Maestro for something creative («add a bass», «darker», «more energy», «surprise me») and, like a brainstorming
session with a producer, it doesn't just change your song: it offers **3 or 4 different options made for your request
and your song**, each with a title, the musical idea it teaches and its code. If your request is too vague, it first
asks you **one** question with answers to click.

- **Listen** plays an option **live over your song**, for as long as you want. Press another option's Listen (or the
  keys **1-4**) and it switches instantly; **A/B** jumps between the last two you heard; **Stop** (or **Esc**) goes back
  to your version.
- **See the code** shows what each option would change, before and after.
- **Pick this one** adds it to your song and explains how the code changed; the others are discarded.
  **Undo the pick** brings the options back.
- **Other options**, **Refine…** («B but softer») or **None** ask Maestro for new ones.

![Maestro's options: listen to each one over your song](docs/screenshots/maestro-options.png)

![After picking: what changed in the code](docs/screenshots/maestro-options-picked.png)

It works with every AI provider, and without AI too (type «give me options» and it builds them from its own ideas and
style recipes). Turn it off with the **Options** switch at the top of the chat to have Maestro apply changes directly.

### Big requests: Maestro makes a plan and goes step by step

Ask for something big («make me a whole salsa song with piano, bass and trumpets», «turn the song into jazz») and
Maestro works like a brainstorming session with a producer: instead of composing everything in one go, it first
**designs a plan of 3 to 6 steps** (rhythm, bass, harmony, melody, effects, structure) and **shows it to you before
touching your song**. If it's missing something important (style, mood…) it asks you one question first.

- **Review the plan**: remove the steps you don't want (×), or **Change the plan…** («add a bridge, no trumpet») and it
  sends you a new one. **All at once** skips the plan.
- **Start** does every step in a row; **Step by step** stops after each one so you can listen and **Continue** when you
  like. Every step is applied to your song, explained like any other answer and **saved as soon as it's done**.
- A bar at the top of the chat shows where you are (2/5, the step it's working on) while the plan runs.

![Maestro shows a plan before touching your song](docs/screenshots/plan-proposed.png)

![The plan running: step 3 of 5 while the first two already play](docs/screenshots/plan-running.png)

**No more lost work when the AI takes too long.** If a step times out, the steps already done stay in your song (even
if you close the studio) and the plan pauses on that step: **Retry step 3** repeats only that one, or **Skip** it.
And if a normal request is too big and times out, Maestro offers **Do it in steps** to turn it into a plan.

![A step took too long: the rest is saved, retry only that step](docs/screenshots/plan-retry.png)

Faster answers, too:

- The AI is only cut off after it **stops sending anything** for 5 minutes (`"ai_timeout"` in `config.json`), not
  while it's still thinking or writing a long answer (before, Claude with your subscription was cut at 3 minutes).
- **Maestro caches what it already loaded or found**: its instructions and the plan's skills are identical in every
  step, so Claude (API key or subscription) and OpenAI-compatible providers reuse them from their prompt cache instead
  of reprocessing them; the Reasoning panel says «Reusing N tokens…». Skills are not re-read from disk on every
  message, and sound searches on the internet (pack indexes, Freesound results, file sizes) are kept in a `cache/`
  folder for a day or a week, so a step or a later session doesn't search again.

Turn it off with the **Plan** switch at the top of the chat. Plans are not used inside genre courses, which already go
step by step.

**Cancel what you sent.** Changed your mind, or it's taking too long? While Maestro is thinking, press **Cancel** in its
message, the send button (it turns into a square) or **Esc**. The AI call stops right away (with Claude on your
subscription, the `claude` process is closed), nothing is applied or downloaded, and your message goes back into the box
so you can change it. Cancelling a plan step pauses the plan with every finished step kept.

![While Maestro thinks: Cancel, or the square send button, or Esc](docs/screenshots/chat-cancel.png)

### Agent network: one specialist per task

![Agents tab](docs/screenshots/agents-panel.png)

Off by default (**Settings → Agents**, one check). Today Maestro answers everything with one big prompt; with the network on, a **router that uses no AI** (rules and keywords, 0 tokens) sends each *clear* request ("lower the kick's volume", "more reverb on the chords") to a **specialist** with a short prompt, only the tracks it needs and its own engine. Big requests, teaching questions, plan steps and doubts stay with **Maestro, the general director**, which is also the fallback.

![Agent network](docs/diagrams/maestro-agents.png)

- **Five directors** (Rhythm, Harmony & melody, Sound, Mix & space, Structure & energy) are plain rules: they pick the specialist and the tracks it sees. **Six specialists** do the work. One path answers each request, never two.
- **An engine list per specialist**: the free **local model**, Claude Haiku, Sonnet or your own model. If an engine is missing, times out or returns invalid JSON, the same role retries once with the next one, then Maestro takes over (two calls at most). Presets: *Balanced* (recommended), *Maximum saving*, *Maximum quality*, or your own.
- **You only say what is wrong.** "The bass sounds muddy": Maestro works out *who* did it (the tracks, parameters and words of the last changes) and asks with one chip only when it is truly unclear. A role that keeps failing gets a **proposal** (change its engine), which you approve in Settings → Agents; the number of failures, the window and the mode (propose, change and tell me, just log) are settings.
- **Quality, in the open**: per role and engine, accepted vs. undone vs. complaints, escalations, speed, free vs. paid tokens, and network off vs. on. It is in Settings → Agents and in the Monitor.
- Measured offline with `tools/agents_bench.py`: the router picked the expected role in 59 of 59 cases (written by us, so only a floor) and the specialist prompt is about 80% smaller than Maestro's. Real token savings show in the Monitor once you use it.

### Help with your code and code palette

**Help**: edited a track and it errors or doesn't sound how you wanted? Press **Help** (it also opens by itself when Tidal
returns an error). Pick what you wanted (no sound, louder, slower, darker…) or describe it, and Maestro finds the problem
(missing `$`, unclosed quotes or brackets, misspelled sounds or effects, things that make it silent), proposes the fix with
before/after, lets you **Listen** before applying, and can go **back to the version that worked**.

**Code palette**: 39 Tidal blocks organized by what you want to do (rhythm, sound, notes and harmony, effects, time and
structure, chance) and by level (first steps, intermediate, advanced). Click one to apply it to the selected track;
Maestro shows and explains the change, and you can undo it.

| Help: Maestro finds the problem and proposes the fix | Code palette by goal and level |
|---|---|
| ![Code help](docs/screenshots/code-help.png) | ![Code palette](docs/screenshots/code-palette.png) |

**Old errors go away**: a track's error clears by itself as soon as that track (or «Play all») plays without errors, and
so does the help box Maestro opened for it. If you change the code after an error, the error turns grey and says it is
from an earlier version; the × on the error box clears it at any time.

![Clear old errors](docs/screenshots/clear-errors.png)

### Blocks view and live highlighting

**Blocks view**: your song as nested visual blocks. Each track shows what transforms it (before the `$`), what it plays
(every step of the cycle as a box, with groups `[ ]`, alternations `< >`, rests `~` and repeats `*`) and its settings
(`#`). Click any block and a **tooltip** tells you what it does and lets you **edit it right there**: change a step (rest,
×2, split, sometimes, add, delete), the mini-notation, a setting's value with a slider, the numbers of a transformation
(`every 4 (fast 2)`), add settings or transformations, or change the tempo. It plays as you edit.

| Your song as nested blocks | Click a block: tooltip to edit it |
|---|---|
| ![Blocks view](docs/screenshots/blocks.png) | ![Editing a block](docs/screenshots/blocks-edit.png) |

**Effects, the same in every view** (0.22). Every effect (`# room`, `# delay`, `# lpf`, `# crush`…) is the same chip in
the **Tracks** view (under each track's code), in **Blocks** and in the **Code** tab (the new *Effects per track* strip above
the code), and Maestro's configurator card has the same controls. Each chip has:

- a **switch** to turn the effect on or off. Off bypasses just that effect and keeps its value, so switching it back on
  restores it exactly. In the code it becomes a Haskell comment, `{- # room 0.4 -}`, which Tidal ignores.
- its **name and value**: click it to open the editor, with what the effect does, the same on/off switch, a slider, the
  exact value and **Remove setting**.
- **+ effect** at the end of the row adds a new one (gain, lpf, hpf, room, delay, pan, crush…).

It plays right away (with Live on) and Undo brings anything back. The editor uses the app's light *Partitura* look, in
every view. In the Code tab, if you have typed changes you haven't applied, the chips wait until you press **Apply**.

| Tracks: click an effect to edit it | Blocks: the same switch and editor (here, room switched off) |
|---|---|
| ![Editing an effect in Tracks](docs/screenshots/effects-tracks.png) | ![Editing an effect in Blocks](docs/screenshots/effects-blocks.png) |
| **Code: effects per track above the code** | |
| ![Editing an effect in the Code tab](docs/screenshots/effects-code.png) | |

**See what is sounding**: while the music plays, the part of each track's code that is sounding right now lights up, step
by step, in the Tracks, Blocks and Code views (like Strudel). SuperDirt tells the app every note it plays.

| In the Tracks view | In the Blocks view |
|---|---|
| ![Live highlighting in Tracks](docs/screenshots/live-highlight-tracks.png) | ![Live highlighting in Blocks](docs/screenshots/live-highlight-blocks.png) |
| **In the Code tab** | |
| ![Live highlighting in Code](docs/screenshots/live-highlight-code.png) | |

### Controls and cards in the chat

**Controls in the chat (agentic UI)**: Maestro puts sliders, a tempo control, a sound selector and a step sequencer right
inside its messages. Moving them writes the Tidal code live, so you see which word changes. Use the sliders button on any
track, the «Tweak with controls» chip, or just ask for controls. There are more: `every` (do something every N cycles),
chance (`degradeBy`, `sometimesBy`), swing, Euclidean rhythms (`bd(3,8)`), a moving filter
(`# lpf (range … $ slow n sine)`), scale and octave, chords, and a **mix desk** with volume, pan and mute for every track
at once. Each one shows the code it writes.

**Configurator card**: ask Maestro for «a card for the bass» (or press the card button on a track, a block or a mixer
strip) and you get a card in the chat with **every value** of that element: what plays, transformations and their numbers,
each `#` setting, plus the track's volume and EQ. The «song card» has tempo, master and every track's volume. Cards always
act on the **current** version of the song and refresh themselves when you change things elsewhere.

| Controls in the chat | Configurator card for the bass |
|---|---|
| ![Chat controls](docs/screenshots/chat-controls.png) | ![Configurator card](docs/screenshots/configurator-card.png) |

### A mix card Maestro builds for you

Tell Maestro «the bass is too loud and muddy» and it answers with a **mix card** for that track right in the chat: volume, a
3-band EQ with an estimated spectrum and an optional low cut. Everything plays live while you move it, and the card has
**Solo**, **A/B with before**, **Keep** and **Undo**, so you can compare with and without the change and go back at any time.
The card is a component Maestro picks from a registry of known components (it can't invent controls), and what you do
with it goes through the same actions as the Mix tab.

![Mix card in the chat](docs/screenshots/chat-mix-card.png)

### Volume for every option, and Match loudness

When Maestro offers options A, B and C, the louder one usually sounds «better» only because it is louder. Each option now has its own
**volume** (– / +) next to Listen, and **Match loudness (auto)** makes them all sound equally loud so you compare the sound, not the level.
If an option would be almost inaudible in your mix, Maestro tells you and suggests how many dB to add (**Apply**).
You can also switch between **Option only** and **In the mix**.

![Volume per option and Match loudness](docs/screenshots/chat-options-volume.png)

### Models per role: works the same with any provider

Settings → Agents has a **Models per role** card: which model answers each role (Maestro with your model, plus the fast,
balanced and maximum ones used by the agent network), with Claude (your subscription or API key), an OpenAI-compatible service
or the local model. Leave a role empty to use the default. You also see the context window, HTTP retries, JSON repairs and
whether structured JSON is on. If the prompt does not fit the window, Maestro trims the skills first, then the session state and the
history; your instructions and your message are never touched. Maestro behaves the same whichever provider you connect.
The **Components** status view (Settings) lists the components and actions Maestro can use.

| Models per role (Settings → Agents) | Components and actions |
|---|---|
| ![Models per role](docs/screenshots/models-per-role.png) | ![Components status view](docs/screenshots/components-status.png) |

### Autotune: Maestro needs the paid AI less and less

Maestro now **tunes its own settings** from what already happened (the AI usage ledger and your feedback), so more orders are
answered by plain rules, then by the free local model, and Claude is the last resort (*de-scaffolding*). **Settings → Autotune**:

- **Mode**: *Off*, *Approval* (default: Maestro proposes, you approve) or *Automatic* (only low-risk changes apply alone; high risk and engine changes always ask).
- **Interruptions and frequency**: how many cards, from which risk, only at quiet moments, mute a rule; run every N requests, daily, weekly or on demand (say «run autotune»).
- **Chat card**: before → after, the evidence, expected effect and risk, with Approve, Dismiss, Why? and Don't ask again. After applying you see the observation, a verdict with a chart and **Undo** (or say «undo last tune»).
- **Parameter versions**: every change is a numbered version; compare any two, see each one's impact, restore (a new version, nothing is rewritten). **Monitor → Autotune** has Health charts, Timeline, Versions and Tokens spent.
- **Recipes and cache from your usage**: repeated answers you accepted become back-tested recipes served without AI; identical teaching questions are answered from a cache.
- **Safety**: a deterministic gate checks every change; frozen goals (latency targets, quality cut-offs, gateway rules, the 2-call cap, your data limits) are never touched; an LLM-invented value is never applied; everything is undoable.

| Settings → Autotune | A card in the chat |
|---|---|
| ![Autotune settings](docs/screenshots/autotune-settings.png) | ![Autotune card in the chat](docs/screenshots/autotune-chat.png) |

| Monitor → Autotune: Health | Parameter versions and impact |
|---|---|
| ![Autotune health](docs/screenshots/autotune-health.png) | ![Autotune versions](docs/screenshots/autotune-versions.png) |

### Songs from older versions are updated when you open them

Songs saved with 0.37 or earlier are updated to the new format **when they load** (from disk, GitHub, a restored tab or a backup).
Tidal Studio keeps a **backup** first, shows a bar («Song updated to 0.38 format… Backup kept») with an **Undo** button, and
refuses any change that would alter how the song sounds. A song saved by a newer version still opens; what this version does not
know is kept and ignored.

### Mix tab

A mixing desk with a volume fader (dB) and a 3-band **equalizer** (lows 200 Hz, mids 1 kHz, highs 4 kHz) for every track,
mute and solo, and a **Master** strip for the whole song. It doesn't touch your track code: when playing it adds `# amp`
and `# eqlow / eqmid / eqhigh` (shown as a `-- mix` line in the Code tab).

![Mixer](docs/screenshots/mixer.png)

So you never lose track of it, every track with a mix shows a small **Mix** tag in **Tracks** and **Blocks** (for
example «Mix · Lows −3 dB», plus Master or Solo when they apply). It reminds you that this is added when the track plays
and isn't in its code; click it to jump to that track's strip in the Mix tab. Negative values are written with brackets,
`# eqlow (-3)`, because Tidal reads `eqlow -3` as a subtraction.

![Mix tag on each track in Tracks](docs/screenshots/mix-badge-tracks.png)

![Mix tag in Blocks](docs/screenshots/mix-badge-blocks.png)

### Timeline: when each sound plays

Tidal tells you *how often* things happen (`"bd*2 [~ sn]"`, `every 4 (fast 2)`, `(3,8)`…), which is hard to picture.
The **Timeline** tab draws *where* every hit falls: time runs left to right (each big column is a cycle, one bar of
4 beats, with lines for beats and sixteenths), one row per sound, and for melodic tracks one row per note, like a
piano roll. Each block is one hit and its length is how long it lasts.

- **Exact, calculated by Tidal itself.** The studio asks TidalCycles (`queryArc`, in a separate GHCi that makes no
  sound) for the events of each track, so polymeters, `euclid`, `every`, `off`, `jux`, arrangement masks… are drawn
  as they will really play. Tracks show a **Tidal** badge. Without the engine it uses an approximate calculator in the
  browser (badge **≈ approx.**).
- **Every hit points to its code.** Hover a block and the piece of the code that makes it lights up (in the track's
  code and in a tooltip, with the bar and beat it falls on and how long it lasts), and the other hits made by the same
  piece light up too. Hover a piece of the code and you see all its hits. Click to pin, and **Go to this piece in
  Tracks** selects it so you can change it.
- **Chance** (`sometimes`, `?`, `degradeBy`…) is marked: Tidal's dice are fixed per cycle, so what you see is what
  will play in those bars.
- Choose 1 to 16 cycles, zoom, move bar by bar, and **Follow the playhead**: while it plays, a line moves across and
  the hits that are sounding glow.

- **Real time.** Under each bar number the ruler shows the **mm:ss** where that bar starts, and the bar selector shows the
  time range on screen, both calculated from the song's BPM (1 cycle = 4 beats).

![Timeline](docs/screenshots/timeline.png)

![Timeline with real time under each bar](docs/screenshots/timeline-time.png)

![Timeline: a hit and the code that makes it](docs/screenshots/timeline-event.png)

![Timeline: a piece of code and all its hits](docs/screenshots/timeline-code.png)

### Arrangement

The Arrangement tab shows every track across 8, 16 or 32 bars. Paint which bars each track plays (it writes
`mask "<…>"`) or start from a preset: build up in layers, drop, break, call and response.

![Arrangement](docs/screenshots/arrangement.png)

### Undo, history and a tidy chat

**Undo, redo and history (rollback)**: every change to the song is saved. Undo/redo buttons (Ctrl/Cmd+Z,
Ctrl/Cmd+Shift+Z) and a **History** list to go back to any earlier version.

![Song history](docs/screenshots/history.png)

**A tidy chat**: the «Clear chat» button (top right of Maestro's panel) empties the conversation without touching your
song, and a «Bring the chat back» chip restores it. «Hide» folds Maestro's ideas away to give the chat more room (the
browser remembers your choice; «Show» brings them back).

| «Hide» Maestro's ideas for a bigger chat | «Clear chat»: the song stays, the chat can come back |
|---|---|
| ![Hide ideas](docs/screenshots/hide-ideas.png) | ![Clear chat](docs/screenshots/clear-chat.png) |

**Dismiss ideas you don't like**: the × on each of Maestro's ideas removes it. The browser remembers it (also after a
reload), the next idea takes its place, and Maestro is told which ideas you dismissed so it won't suggest them, or near
copies, again. «Bring them back» undoes it.

![Dismiss ideas](docs/screenshots/dismiss-ideas.png)

### Instruments

**Real instrument photos** (openly licensed, from Wikimedia Commons, see [CREDITS.md](CREDITS.md)): a drum kit where you
press each piece (bd, sn, hh, ho, toms, crash, rimshot) to hear it and learn its Tidal name, then choose its steps and add
it; piano, bass, guitar, sax, trumpet, marimba and kalimba with an on-screen keyboard that writes your melody as code.
Every component in the catalog also has its own icon.

| Drum kit: press a piece, learn its name | Instruments with a keyboard |
|---|---|
| ![Drum kit](docs/screenshots/instruments-drums.png) | ![Sax](docs/screenshots/instruments-sax.png) |

### Instrument library: 600+ specific instruments

Like GarageBand, but for Tidal: a harpsichord, a double bass played pizzicato, a Steinway B, a celesta, a sitar, a
theremin, a church organ, a koto… **634 specific instruments** in 21 categories (pianos, keys, organs, early music,
mallets, guitars, basses, strings, brass, woodwinds, voices, world, percussion, synth leads/pads/basses/keys/FX, synth
engines, sound FX and your own). Open it with the speaker button at the top or the **600+ Library** card. Search in
English or Spanish («clavecín» finds the harpsichord), filter by downloaded or by source, and press any card to **hear
the real recordings** before downloading anything. Each instrument is a few MB and is only downloaded when you ask for it.

Pick a version (the same instrument from different sound sets, or articulations like arco and pizzicato), play the
keyboard to write a melody, and **Add as a track**: you get the Tidal code (`n "c5 e5 g5" # s "harpsichord_fluid"`), and
it plays with notes just like a synth, because each note is mapped to the nearest real recording. Recordings come only
from freely licensed sets: VSCO 2 Community Edition and VCSL (CC0), Salamander grand piano (CC BY), and the FluidR3,
MusyngKite and FatBoy General MIDI sound sets (CC BY / CC BY-SA). Credits go to `samples/CREDITS.md` on download.

| Browse by category, hear it, add it | Search in your own words |
|---|---|
| ![Instrument library](docs/screenshots/instlib-browse.png) | ![Search: double bass](docs/screenshots/instlib-search.png) |

**Your own instruments.** Drop a **SoundFont (.sf2)** and pick which of its sounds to import (looped notes are unrolled
so they last), a **.zip with an SFZ**, a folder of **recordings with the note in the name** (`Violin_C4.wav`, `060.wav`),
or **a single sound** tuned from the note you choose. They show up in **My instruments** and play with notes too.

**Synth engines.** Besides 15 new built-in synths (Rhodes, organ, strings, pad, brass, choir, Juno, acid, wobble…), the
**Synth engines** page installs free plugins with one button: **sc3-plugins**, **Mi-UGens** (Mutable Instruments
Plaits, Braids and Rings: 16 + 16 + 6 models in the library) and **VSTPlugin**, which lets SuperDirt play **Surge XT**
(its factory sounds appear in the library) and **Vital**. Tidal gets the parameters it needs:
`d1 $ n "c e g" # s "plaits" # engine 5 # timbre 0.3 # harm 0.5 # morph 0.6`.

| Add your own: SoundFont, SFZ, recordings | Synth engines with one button |
|---|---|
| ![Import a SoundFont](docs/screenshots/instlib-import.png) | ![Synth engines](docs/screenshots/instlib-engines.png) |

**A photo for every instrument, and pin it as a component.** Every instrument shows a real photo from Wikimedia
Commons. Press **Wikimedia photo** to search Commons for another one: only freely licensed photos (CC0, public domain,
CC BY, CC BY-SA) are shown, and the one you pick is saved with its author and license, which are always shown under it.
Press **★ Pin** and the instrument becomes a card in the studio's instrument row, next to the piano and drums, ready
to open with one click.

| Pick a photo from Wikimedia Commons | Pinned as a card in the studio |
|---|---|
| ![Wikimedia photo picker](docs/screenshots/instlib-wikimedia.png) | ![Pinned instrument card](docs/screenshots/instlib-pinned.png) |

**Maestro knows them too.** Ask for «a harpsichord on the chords» or «a double bass in pizzicato» and Maestro uses the
exact instrument from the library. If it is small it is downloaded right away; if it is big, Maestro asks first.

### One library for every sound

There is no difference any more between the sounds that come with Tidal Studio and the ones you downloaded:
**everything is in one Library** (the books and speaker buttons in the top bar open it). Dirt-Samples, the SuperDirt
synths, the 600+ instruments of the instrument library, your uploads, Freesound, packs, what Maestro downloaded,
your long loops and even your MIDI keyboard show up in the same list, with the same search (Spanish or English, with or
without accents: «organo» finds every organ) and the same buttons: **listen**, **download** (one click, with its size)
and **add** to your song. Filter by kind (hits, instruments, synths, loops, engines), by family or by what is ready to use,
still to download or yours. Where it came from is just a small tag. If a sound of yours has the same name as a built-in
one, yours plays and the Library says so. The files stay where they were; only the way you see them changed.

![One library: every sound in the same list](docs/diagrams/library.png)

![The Library: built-in and downloaded sounds in one list](docs/screenshots/library.png)

### Replace a sound by selecting its name

Double-click (or select) the name of a sound in your code, like `superpiano` or `bd`, in a track or in the Code tab. A
card appears: **«Replace superpiano with…»**, with similar sounds from your library (same family, same role, similar
tags and range): first the ones you already have, then ones that download in one click. If none fits, **search**. Press ▶
to listen to each option, then pick one: **just here**, **in this track** or **in the whole song**. If it needs
downloading, it downloads first, and **Undo** takes it back. Sample numbers like `bd:3` stay when you swap one hit for
another, and the card warns you when a hit becomes a tuned instrument (or the other way round). **More ideas from
Maestro** asks your AI for three alternatives and why.

| Similar sounds, the ones you have first | Or search the whole library |
|---|---|
| ![Replace superpiano with similar sounds](docs/screenshots/replace-sound.png) | ![Search for another sound](docs/screenshots/replace-sound-search.png) |

### Sample library

Sounds by type (kicks, snares, hats, percussion, breaks, basses, melodic, pads, voices, FX, synths). Listen to them, use
one on a new track, or put it on the selected track keeping the same rhythm. Upload your own files (WAV, AIFF, FLAC, OGG)
or **search Freesound** (free API key) filtering by license; downloads are ready for Tidal and credits for CC BY sounds are
written to `samples/CREDITS.md`. The **Packs** tab browses community packs on GitHub (about 70 drum machines, Uzu drumkit,
VCSL, a grand piano, SP-12, mridangam, or any `github:user/repo` with a `strudel.json`): listen, install one sound or a
whole drum machine. **Installed packs and Freesound sounds load into SuperDirt right away**, without restarting the
engine. In your own samples you see the **waveform**, drag to choose a piece, listen to it and use it
(`# begin … # end …`). Maestro knows your library and can use it.

| Built-in sounds by type | Online packs: whole drum machines |
|---|---|
| ![Sample library](docs/screenshots/sample-library.png) | ![Online packs](docs/screenshots/online-packs.png) |
| **Search Freesound by license** | **Waveform and trimming** |
| ![Search online](docs/screenshots/samples-online.png) | ![Trim](docs/screenshots/sample-trim.png) |

### Maestro downloads the sounds it needs

If your song would sound better with something you don't have yet (a real cowbell, a vinyl crackle, a marimba, a grand
piano…), **Maestro looks it up on the internet by itself**. It only picks sounds with free licenses: community packs
(VCSL CC0, Uzu drumkit public domain, Salamander piano CC BY, mridangam CC BY-SA, no key needed) and, if you added a free
key, Freesound (CC0 and CC BY). It downloads the sound, writes the credits to `samples/CREDITS.md`, loads it into
SuperDirt and uses it in the code, all before the answer reaches you. The chat shows what it downloaded: its name in
Tidal, where it comes from, the license, a **Listen** button and **Another sound** to swap it for the next result.

Big packs (many files or several MB, like a whole piano) are not downloaded without asking: press **Download** or just
answer «download it». If nothing with a free license turns up, Maestro uses a similar sound you already have so the song
keeps playing. It works with every AI provider (it is part of Maestro's answer, not a feature of one AI) and inside the
options to audition. Turn it off with **Web samples** above the chat. Without AI, write «download a marimba sample».

| Downloaded and already playing | Big pack: Maestro asks first |
|---|---|
| ![Maestro downloaded a cowbell and a vinyl crackle](docs/screenshots/web-samples.png) | ![Asking before downloading a grand piano](docs/screenshots/web-samples-ask.png) |

### Long loops: a library that knows what to do with them

Downloaded full loops (a 4-bar reggaeton beat, a bassline, a piano riff) are not hits: in Tidal they have to be stretched
to your tempo or they drift and overlap. Open the library on **Long loops** and **drop your loops anywhere in the studio**:
single files, **whole folders** or a **.zip** with a pack (WAV, AIFF, FLAC, OGG, MP3), with a progress bar. Each loop
becomes its own sound, is loaded into SuperDirt right away and is **analysed**: tempo (from the file name, «95BPM», or by
listening to the beats), number of bars, key (for tonal loops), type (drums, bass, melody, chords, vocals, texture) and
where each hit lands (kick, snare or hats). If something is detected wrong, fix the BPM, bars, key or type by hand.

Every loop shows its waveform, its tags and how it fits your song («already at your tempo», «+6% speed, +0.9 semitones»
or «half-time»), and is sorted by how close it is to your tempo. **Listen** plays it in the browser at your song's tempo.
**Add as track** writes the right code for you, and the scissors open four ways to use it, each with its explanation:

- **At tempo**: `loopAt 4 $ chop 32 $ s "dembow" # cut 1`. `loopAt` makes it last exactly 4 cycles (bars) of your song,
  `chop` keeps it in sync even if you start halfway, and `# cut 1` stops one pass from overlapping the next.
- **Variations** so it doesn't repeat: `splice 16 "<[0 1 … 15]!2 [… [12 12] [13 13] …] […]>"` plays the original twice,
  then a fill and a version with swapped slices.
- **A section**: pick bars and get `# begin 0.25 # end 0.5`.
- **Slices**: click the slices (coloured by what they hold: kick, snare, hats) to hear them and build your own order.

**Maestro knows your loops** with their tempo, bars, key and hits, and gets the code ready to use. If it ever writes a loop
«bare» (`s "dembow"`), the studio adds `loopAt` and `# cut 1` for it. When it downloads a loop from the internet it asks
for one at your song's tempo (and key), analyses it as soon as it lands and fits it to the tempo. «Find loops in my
library» analyses long sounds you already had. Without ffmpeg, MP3/OGG files are decoded by the browser for the analysis.

| Drop loops, files, folders or a zip | Variations so it doesn't repeat |
|---|---|
| ![Long loops loaded and analysed](docs/screenshots/loops-loader.png) | ![Variations with splice](docs/screenshots/loops-variations.png) |
| **Build your own order with the slices** | **In the song, at your tempo** |
| ![Slices view](docs/screenshots/loops-slices.png) | ![Loops as tracks](docs/screenshots/loops-track.png) |

### Skills and plugins

Maestro loads music **skills** (`SKILL.md`, the same format as Claude's Agent Skills) and shows under each answer which
ones it loaded and used. Install more skills, or whole **Claude Code plugins and marketplaces**, by pasting a GitHub link
in the Skills panel: their skills join Maestro's and their commands work in the chat as `/name`. Details in
[Skills](#skills) and [Plugins](#plugins) below.

| Under every answer: which skills were loaded and used | The Skills panel: turn on, always load, view, install |
|---|---|
| ![Skills in the chat](docs/screenshots/skills-in-chat.png) | ![Skills panel](docs/screenshots/skills-panel.png) |
| **Plugins: a whole Claude Code plugin from a GitHub link** | |
| ![Plugins panel](docs/screenshots/plugins-panel.png) | |

**Skills à la carte** (0.20). Maestro no longer sends whole skills with every message. It splits each skill and its
reference files into sections and, for each message, sends only the introduction and the sections that fit what you
asked (and the course step), picked by a local search on your computer, without AI. The catalog lists only the skills
that may fit; the always-loaded route sends only its part for this step. Below each loaded skill goes the index of the
sections it didn't send: if Maestro really needs one, it asks for it and gets it in a second call, only then. With the
included skills this sends about **55% fewer skill characters** per message. Under each answer you see how many
sections of each skill were loaded and which one Maestro asked for; the RAG monitor shows the characters sent next to
what sending them whole would have cost, and **Router limits → How to load skills** switches back to whole skills.

| Under the answer: sections loaded, and the one Maestro asked for | RAG monitor: skill characters sent vs whole |
|---|---|
| ![Skills à la carte in the chat](docs/screenshots/skills-a-la-carte.png) | ![Skills in the RAG monitor](docs/screenshots/monitor-skills.png) |

**Six more skills included, and a skills index that stays** (0.21). Tidal Studio now ships six more MIT skills, text
only: **music-evaluate** and **music-compose** (evaluate a draft, name the weakest element first, keep what you
approved) and **arrangement-advisor**, **melody-writer**, **hook-writer** and **prosody-checker** (lyrics; off by
default). Each card shows where it comes from, its license and the exact commit; a skill whose files don't match the
manifest is quarantined and never sent. Skills are found through a **persistent index** (SQLite FTS5 in the app's data
folder): it updates itself when a skill changes, survives restarts (7 ms to check on start) and can be rebuilt from the
panel; the Markdown files remain the source. Maestro gets small sections **with the parent section and the exceptions
they depend on** («never cross the clave» travels with the bass tumbao), Spanish music words are translated to the
English the skills use, and the budget is about 2,000 tokens (3,500 for multi-track requests). On a 60-request test set
the right section arrived in 59 of 60 requests (0.20: 49), with exceptions in 100% of the cases that need them (0.20:
50%), at a similar size. Whether it sounds better is for your ears: the blind A/B is ready for your votes.
Maestro no longer depends on your global Claude Code: it uses the plugins the app downloads into `my-plugins/`, and the
Claude CLI runs isolated from `~/.claude` skills, so you can uninstall the plugin from your Claude and keep it in Maestro.

| Skills panel: the index, and where each skill comes from | The new included skills (prosody-checker comes off) |
|---|---|
| ![Skills index](docs/screenshots/skills-index.png) | ![Included skills](docs/screenshots/skills-bundled.png) |
| **Under the answer: sections sent, and the ones that carried context** | **RAG monitor: each section, why it was sent, and its tokens** |
| ![Sections with context in the chat](docs/screenshots/skills-context.png) | ![Index in the RAG monitor](docs/screenshots/monitor-index.png) |

**Your own changes count as memory candidates** (0.21). Changing a track's sound yourself (in Blocks, the code or the
sound picker) counts like picking it by ear: 3 times the same sound for the same role and genre becomes a memory of
that genre. And if you keep choosing the same kind of option among Maestro's (the sparsest, the slowest, the one with
fewer layers…), Maestro proposes a memory, which always waits in your **Inbox** for you to decide.

### How Maestro decides, and its reasoning

Every answer that relied on a skill opens with **How I decided**: one row per musical decision (style, rhythm,
tempo, bass, harmony, melody, instruments, effects, mix, structure) with the skill it consulted, the rule or advice
it took from it, and what it did with it (track, value, code). Only skills whose content was actually loaded for that
message can appear there, so a rule can't be made up from a skill's name. Click a skill to open it.

While **Maestro is thinking…**, a faint grey **Thinking** line shows what it is doing, like a typical coding harness:
reading your song, which skills it picked and why, who it is asking, and Claude's own reasoning as it streams.
Click it to unfold; after the answer it stays under the message as **Reasoning**. With an Anthropic API key it uses
adaptive thinking with summarized display; with your Claude subscription it reads the `claude` CLI's `stream-json`
output; OpenAI-compatible models show `reasoning_content` when they return it. Providers that don't share their
reasoning show only the steps.

| How I decided | Reasoning |
|---|---|
| ![How I decided](docs/screenshots/skills-decisions.png) | ![Reasoning](docs/screenshots/reasoning.png) |

### Connect your AI, with automatic detection and Diagnostics

Choose an OpenAI-compatible endpoint, an Anthropic API key or **Claude with your subscription** in **Settings**. With your
subscription, the studio finds the `claude` command your terminal uses and shows what it detected: path, version, whether
you are signed in, default model, endpoint and API key. **Automatic** picks the right connection for you (your plan if you
are signed in, otherwise the same setup as your terminal). If Maestro doesn't answer, press **Diagnostics**: it checks
your terminal environment, the `claude` command, sign-in, connection mode, model and a live test step by step, tells you
how to fix what fails, and **Test models** tries each model so you can **Use** one that works. **Copy report** gives you
a text summary with keys masked. Details in [Setting up the AI](#setting-up-the-ai).

| Detected on this computer | Diagnostics and Test models |
|---|---|
| ![Claude detection](docs/screenshots/claude-detect.png) | ![Diagnostics](docs/screenshots/diagnostics.png) |

### Themes: 152 looks, same app

**Settings › Look** has 152 themes. Pick one and the whole app changes look (colors, typeface, corners, button shape,
borders, shadows, icon stroke) while the layout, the top bar, the music icons and the instrument photos stay exactly
the same. **Partitura** is the default. Twelve **angular** themes use square corners and angular icons. Light and dark
filters and a search box help you find one; the choice is remembered. Themes are generated from design-system tokens
(Apache-2.0, see `web/themes/NOTICE.md`) with `tools/gen_themes.py`, each one named after its design system (Apple, Spotify, Linear…) and without logos: **they are unofficial themes, not affiliated with those brands**. Each one is checked for readable text contrast, and
the fonts are bundled (free licences), so it all works offline.

| Settings › Look | An angular theme |
|---|---|
| ![Theme picker](docs/screenshots/themes-picker.png) | ![Angular theme](docs/screenshots/theme-angular.png) |

| A dark theme | A round theme |
|---|---|
| ![Dark theme](docs/screenshots/theme-dark.png) | ![Round theme](docs/screenshots/theme-round.png) |

### A real app on your computer

Tidal Studio installs as a **native app** with everything inside (TidalCycles, SuperCollider, the sounds, Python): it
opens in its own window with no Terminal, starts the sound engine in the background and stops it when you close it.
Download the installer for your system (version 0.38.0; newer ones appear on the [latest release](https://github.com/vsalesa/tidal-studio/releases/latest)):

| System | Download | Then |
|---|---|---|
| **Mac** (Apple Silicon) | [TidalStudio-0.38.0-macOS-AppleSilicon.pkg](https://github.com/vsalesa/tidal-studio/releases/download/v0.38.0/TidalStudio-0.38.0-macOS-AppleSilicon.pkg) | [Mac steps](#easiest-the-all-in-one-mac-installer) |
| **Windows** 10/11 (x64) | [TidalStudio-0.38.0-Windows-x64-Setup.exe](https://github.com/vsalesa/tidal-studio/releases/download/v0.38.0/TidalStudio-0.38.0-Windows-x64-Setup.exe) | [Windows steps](#windows-the-all-in-one-installer) |
| **Linux** (Ubuntu 22.04+, Debian 12+) | [tidal-studio_0.38.0_amd64.deb](https://github.com/vsalesa/tidal-studio/releases/download/v0.38.0/tidal-studio_0.38.0_amd64.deb) | [Linux steps](#linux-ubuntu-2204-debian-12-the-deb-package) |

### Tidal Studio updates itself

When a new version comes out, the app tells you: at startup and every 12 hours it checks the
[releases on GitHub](https://github.com/vsalesa/tidal-studio/releases) and shows a card with what's new. **Update now**
downloads the installer for your computer (the Apple Silicon `.pkg` on a Mac, `Setup.exe` on Windows, the `.deb` on
Linux) with a progress bar and checks it against the SHA-256 that GitHub publishes. **Install and restart** closes
Tidal Studio, runs the installer (your Mac asks for your password, Windows for permission) and opens the new version.
Your songs, samples, plugins and settings are left alone, and a backup is made first ([your data, safe](#your-data-safe-across-updates)). **Later** hides the card until tomorrow and **Skip this
version** until the next one.

| A new version is out | Downloading, with progress |
|---|---|
| ![Update available](docs/screenshots/app-update.png) | ![Downloading the update](docs/screenshots/app-update-download.png) |

| Ready: one click installs and reopens | Settings › Updates |
|---|---|
| ![Ready to install, with what's new](docs/screenshots/app-update-ready.png) | ![Update settings](docs/screenshots/app-update-settings.png) |

In **Settings › Updates** you see your version, can **Check for updates** by hand (on the Mac also from the menu
**Tidal Studio › Check for Updates…**) and untick **Check for new versions automatically** so it never looks by itself.
If you run Tidal Studio from the source folder, it only tells you about the new version: update with `git pull`.

### Your data, safe across updates

Since 0.25 your data has **its own folder, outside the program**, so an update can replace the whole program without
touching what's yours: `~/Library/Application Support/Tidal Studio/data` on a Mac, `%LOCALAPPDATA%\Tidal Studio\data`
on Windows and `~/.local/share/tidal-studio/data` on Linux (`data/` inside the folder if you run from source). Folders
are named by what they hold, the same as on GitHub: `songs/`, `memory/`, `sounds/`, `knowledge/` and `backups/`, plus
`config.json`, `samples/`, `recordings/`, `my-skills/` and `my-plugins/`. The first time 0.25 starts it moves what
older versions kept inside the program copy, without overwriting anything.

- **A backup before every update** and the first time a new version starts, before any database opens. Databases are
  copied consistently even while the app is open, every file is checked with SHA-256 and the last 5 are kept.
- **Restore** in **Settings → Storage → Your data, safe**: it applies the next time you open the app and first saves
  your current state, so a restore can be undone too. **Back up now** makes one whenever you want.
- **Your songs also as files** in `songs/<name>/` (`song.tidal`, `song.json`, `song.musicxml`, like on GitHub). If the
  window ever loses «My projects» (another port, a new profile, a reinstall), the studio brings them back on its own.

| Settings → Storage → Your data, safe | «My projects» brought back from your data folder |
|---|---|
| ![Backups and restore in the storage panel](docs/screenshots/data-safe.png) | ![Songs recovered from the data folder](docs/screenshots/songs-recovered.png) |

### How many tracks: 12 by default, up to 64

A song starts with **12 tracks**, `d1` to `d12`: the standard start, enough for every course (the reference drummer
uses the last four). Since 0.25.1 the number is a setting: **Settings → Limits → Tracks**, from 12 to 64. The studio then writes
its TidalCycles boot file with `d1`…`dN` and starts SuperDirt with one effects channel («orbit») per track, plus one for
the MIDI keyboard. Each orbit keeps its own reverb and delay running, so more tracks use more CPU even when they are
silent: 16 is fine on any recent computer, above 32 only if you really need them. Saving restarts the sound for a few
seconds; Maestro, MIDI import and `.tidal` files follow the new number.

| Settings → Limits → Tracks |
|---|
| ![The number of tracks in Settings, with what it costs in CPU](docs/screenshots/tracks-setting.png) |

### Every limit, configurable

Every other cap of the studio is a setting too, in **Settings → Limits** (since 0.25.1), grouped by what it affects:
what Maestro reads in each message (samples and instruments it sees, skills and knowledge budgets, length of each
memory, max time of an answer), the files you can open or upload (.tidal, MIDI, audio, loop packs, plugins), sound
(note length of imported instruments, seconds Sound Lab measures, real drummer bars, timeline cycles) and songs
(songs recovered from your data folder, GitHub sync, undo steps). The defaults are the values the studio always had;
each number has a safe minimum and maximum, a **Default** button next to it and **Reset all limits** at the end. Raising
a limit gives more room at the cost of more memory, more tokens or slower answers. Every setting (these and the
rest of Settings) applies the moment you press **Save**, without restarting the app.

| Settings → Limits |
|---|
| ![Every limit of the studio in Settings, each with its default](docs/screenshots/limits-setting.png) |

### Interactive tutorial

The first time you open the studio, Maestro walks you through everything in 22 short steps (play the drums, add tracks,
effects, chat controls, ideas, recipes, blocks, arrangement, code, library…). Each step waits for you to do it, and you
can repeat it from the cap button.

![Tutorial](docs/screenshots/tutorial.png)

### Open and save Tidal files

The **File** menu opens and saves ordinary TidalCycles files (`.tidal`, `.hs`), wherever they are on your computer, so
you can move songs between Tidal Studio and any Tidal editor (Pulsar, VS Code, Vim…).

- **Open…** (`Ctrl/⌘+O`) reads the file and turns every `d1 $ …` … `d12 $ …` and every `p "name" $ …` into a track. A
  short comment just above a pattern becomes the track's name, `setcps` becomes the BPM, and patterns inside a `do` block
  are split into tracks too. Anything that isn't a track (`let` definitions, `once`, imports, block comments…) is kept
  **intact** in an **Extra code** card above the tracks, which is evaluated before the tracks when you press Play all.
  `hush` lines are left out (here the Hush button does that).
- **Save** (`Ctrl/⌘+S`) and **Save as…** (`Ctrl/⌘+Shift+S`) write a clean `.tidal` that plays in any Tidal editor: the
  mix is written as `# amp … # eqlow …` lines, muted tracks are commented out, and one comment line
  (`-- tidal-studio: {…}`) remembers the name, track types, solo and master, so reopening the file loses nothing.
- **Recent files**, a **saved / unsaved changes** indicator above the song name (and a dot on the File button), and a
  **Save changes?** prompt before you close a file with changes.
- It uses your system's own dialogs: the native panels in the Mac app, the Windows file dialog, and zenity/kdialog on
  Linux. In a plain browser it falls back to the browser's file picker, or lets you type the path to save to.

| File menu with recent files | Unsaved changes? |
|---|---|
| ![File menu](docs/screenshots/file-menu.png) | ![Save changes prompt](docs/screenshots/file-unsaved.png) |

![A Pulsar file opened as tracks, with its let definition kept in Extra code](docs/screenshots/file-open.png)

### Several songs open at once, in tabs

Each song you open gets its **own tab**, like in a browser or a code editor, so you can keep a work in progress, a
`.tidal` file from your disk and a version from GitHub open side by side and jump between them.

- **Everything opens in a new tab**: File → **Open file…** (from your disk), **Open from GitHub…**, a recent file,
  **My projects**, **New project**, a genre course or an imported song. Your current song stays open in its own tab.
  Opening something that is already open (the same file, the same GitHub song) just takes you to its tab.
- **Each tab keeps its own song**: tracks, code, Blocks, Mix, arrangement, Maestro's chat, undo history and the file it
  belongs to. Only the tab in front plays: switching tabs stops the old song and, with Live on, plays the new one.
- **Close** a tab with its **×** (or the middle mouse button, or File → **Close file / Close tab**). If its file has
  unsaved changes, the tab shows a dot and asks **Save / Don't save / Cancel** first. The song is still kept in
  My projects, so closing a tab never loses work.
- Tab icons tell you where each song lives: a page for a file on your disk, a cloud for GitHub, a note for a song kept in
  this browser. Hover a tab to see its full path. The **+** at the end starts a new song.
- Shortcuts: `Alt+1…9` jumps to a tab and `Ctrl+Alt+←/→` to the previous or next one. In the Mac app, `⌘T` new tab,
  `⌘W` close tab and `⌘⇧[` / `⌘⇧]` to move between tabs.
- Your open tabs come back the next time you open the studio.

![Four songs open in tabs: two projects, a file from the disk and a file with unsaved changes](docs/screenshots/tabs.png)

| File menu: open from disk or GitHub, close the file | Closing a tab with unsaved changes |
|---|---|
| ![File menu with Open from GitHub and Close file](docs/screenshots/tabs-file-menu.png) | ![Save changes before closing the tab](docs/screenshots/tabs-close-ask.png) |

### Import a song as a starting point

**New project → From a song** (or **File → Import a song**) takes a song you like and turns it into a base for a
**new** song of your own.

- **MIDI (`.mid`)**, fast and exact: every MIDI track becomes a Tidal track. Drums (General MIDI channel 10) are split
  into kick, snare & claps, hats & cymbals and toms; bass, chords and melody become `note "…" # s "…"` patterns with
  real note names (`a3`, `[f5,a5,c6]`). Notes are snapped to the simplest grid that fits, so the code stays readable
  (`s "bd*2"`, `s "[~ sn]*2"`), and each bar becomes one cycle (`<bar1 bar2 …>`).
- **The song's recipe**: tempo, meter, key, chord progression with Roman numerals (`i bVI bIII bVII`), groove (straight
  or swung, how many kicks) and structure (repeated 4-bar blocks: `A B A B`). The **whole song** is imported by
  default (no length limit) and a status bar says how much came in ("Whole song imported: 24 bars"); click a part of
  the structure, or pick a start bar and a number of bars, to load just one section.
- **Create a new song inspired by it**: Maestro gets the recipe and is told to *transform, not copy*: keep the tempo,
  groove, kind of progression and energy, write a new melody, change chords, instruments or key, and explain what it
  borrowed and what it changed. Without AI you get a step-by-step list of ways to make it yours. **Study it as is**
  just loads the tracks so you can press Explain on each one.
- **Audio (mp3, wav, flac, ogg, m4a, aiff)**, approximate: the first time it offers to install free offline tools
  (~1-2 GB, in `~/.tidal-studio/audio-tools`). First it separates drums, bass, vocals and the rest, then **basic-pitch**
  (Spotify) turns each one into notes and **librosa** finds the beat. The result is aligned to the bars, and chords are
  written as Tidal chord names (`a4'minor f4'major`). It's a skeleton to study and reinvent, not an exact copy.
- **Two separators, you pick per song:**
  - **Quality: MSST** ([Music-Source-Separation-Training](https://github.com/ZFTurbo/Music-Source-Separation-Training)
    by ZFTurbo, MIT) with its **SCNet XL** model for drums, vocals and the rest, plus Demucs for the bass. The model
    (214 MB) downloads the first time you use it. Recommended on Apple Silicon (it runs on the GPU through MPS) and on
    computers with an NVIDIA card.
  - **Fast: Demucs** (Meta) for everything. Recommended on computers without a graphics card, where MSST takes about 6×
    the song's length.
  - If MSST fails on your computer, it falls back to Demucs on its own. If you already had the audio tools installed, Tidal Studio offers to update them.

  How we chose: on 8 songs from the MUSDB18 test set (median SDR in dB, higher is better), compared with Demucs, SCNet XL
  separated drums better (9.0 vs 6.8), as well as vocals (11.9 vs 9.5) and the rest (5.5 vs 4.8), but the bass worse
  (6.2 vs 8.8). That's why the bass comes from Demucs. BS-RoFormer scored a little higher (avg 8.5 vs 8.1), but its
  model is 527 MB and it's 40% slower.

  | Pick the separator | Separating with MSST |
  |---|---|
  | ![Choose MSST or Demucs, with the expected time](docs/screenshots/import-separator.png) | ![MSST separating the instruments, with its progress](docs/screenshots/import-audio-msst.png) |
- Everything stays on your computer. If the song isn't yours, use it to study and publish what you create, not the copy.

| The song's recipe and its Tidal tracks | From an mp3 or wav |
|---|---|
| ![Imported MIDI: tempo, key, chords, structure and tracks](docs/screenshots/import-result.png) | ![Imported audio: chords and bass recovered](docs/screenshots/import-audio-result.png) |

**Whole song:** a MIDI is imported in full by default, and the status bar shows how many bars came in. Pick a number of bars in *Bars* if you only want a section.

![Whole song: all 24 bars of the MIDI converted](docs/screenshots/import-whole-song.png)

![The imported song as a new project, with Maestro's ideas to make it yours](docs/screenshots/import-studio.png)

### Generate from your MIDI, in any style

**New project → Generate from my MIDI** (or **File → Generate from my MIDI**) takes a MIDI of yours, keeps the parts
you choose and writes the rest in the style you pick. It works offline, without AI, and Maestro can vary it afterwards.

1. **Upload your MIDI** (export it from GarageBand, Logic, MuseScore or Ableton) and pick the bars to use (1-16).
2. **Pick a style**: merengue, salsa, cumbia, reggaeton, bossa nova, jazz, funk, house, techno, drum & bass or lo-fi.
3. **Choose what to keep**: your **melody** (note for note, played on one of the style's instruments), your **chords**
   (played the way the style plays them, with sevenths in jazz, bossa, funk, house and lo-fi), your **bass** line, your
   **drums** and your **tempo**. Parts your MIDI doesn't have in that section are greyed out.
4. **Generate**: the drums come from the genre course, the bass and the accompaniment use the rhythms measured in real
   songs played over your chords (the merengue bass jumps root-fifth and leads into the next chord, the salsa bass
   plays the tumbao and anticipates the next chord…), and a new melody, if you don't keep yours, is written as
   call and response: bar 1 asks, bar 2 answers, bar 3 repeats the question over its chord and bar 4 closes.
   If you don't keep your chords, you get the style's typical progression in your key (relative minor or major when
   the style needs it).
5. Each track says where it comes from (**from your MIDI**, **style**, **new**) and why. **Listen**, try **Another
   version** (a new melody and pattern variation) or **Change style**, and **Use this version** when you like it.
   Maestro then lists what it did with each track and offers **Turn it into a whole song** (intro, verse, chorus,
   bridge and ending with a plan) or **Generate another version**.

**No style is the default (0.32):** your MIDI comes back as is, whole, with all its tracks; pick a style only to have it rewritten.

![Generate from my MIDI: No style by default](docs/screenshots/midi-generate-nostyle.png)

In the genre courses, **Make my MIDI Merengue** (or the course's style) does the same from your example MIDI.
The song import's result has **Generate in a style…** too.

| 1. Upload your MIDI | 2. Style and what to keep |
|---|---|
| ![Generate from my MIDI: upload](docs/screenshots/midi-generate-upload.png) | ![Pick a style and what to keep from your MIDI](docs/screenshots/midi-generate-style.png) |
| **3. Your version, track by track** | **4. In the studio, with Maestro** |
| ![The generated tracks: from your MIDI, style or new, and why](docs/screenshots/midi-generate-result.png) | ![The generated song in the studio, explained by Maestro](docs/screenshots/midi-generate-studio.png) |
| **From a genre course** | |
| ![Make my MIDI Merengue in the course](docs/screenshots/midi-generate-course.png) | |

### Play your MIDI keyboard: it sounds and turns into Tidal code

Plug in your piano or MIDI keyboard (USB; a class-compliant one with a USB-B to USB-C cable needs no driver) and
press **MIDI keyboard** in the top bar. A panel opens at the bottom of the studio:

- **It sounds right away** with the sound you pick (superpiano, Rhodes, organ, pads, synths, the instruments you
  pinned in the library or any sound your song already uses). SuperCollider listens to the keyboard and plays each
  note through SuperDirt, so it works in the Mac app too. Choose the **keyboard**, the **channel**, the **octave**
  (− / +, or Z and X) and turn **Play sound** off if your piano already makes its own sound.
- **No keyboard at hand?** Click the keys on screen or play with your computer keys (A W S E D F T G Y H U J K = C to C).
- **Record**: with a count-in and metronome, or, if your song is playing, from its next bar and at its tempo, so what
  you play fits right in. **While you play, the Tidal code is written live** under the keyboard.
- **Stop and translate**: your take becomes Tidal tracks, one per hand (**Left hand** and **Right hand**, or
  everything in one track), snapped to the simplest grid that fits (quarters, eighths, sixteenths or triplets; you
  can change it, and the BPM), with the key and the chords it found. The sustain pedal holds notes like a real piano.
- **Turn what I just played into code**: no need to have pressed Record. It takes your last phrase.
- Then: **Listen**, **Add to my song**, **Ask Maestro** (it adds the tracks and Maestro explains what you played,
  in music and in code, and suggests how to continue), **Generate in a style…** (your take goes into
  [Generate from your MIDI](#generate-from-your-midi-in-any-style)), **New song from this**, or download it as **.mid**.

No piano yet? `python3 tools/virtual_midi.py` plays a phrase on a virtual keyboard (add `--fake-song` to also
simulate a song playing, `--port` for a real virtual MIDI port with `pip install mido python-rtmidi`).

| 1. Your keyboard, live | 2. Recording, code as you play |
|---|---|
| ![The MIDI keyboard panel lighting up the notes you play](docs/screenshots/midi-keyboard.png) | ![Recording in time with the song, with the Tidal code written live](docs/screenshots/midi-recording.png) |
| **3. Translated into Tidal, hand by hand** | **4. Maestro explains it and suggests what's next** |
| ![Left and right hand as Tidal tracks, with key and chords](docs/screenshots/midi-result.png) | ![The tracks in the song and Maestro explaining what you played](docs/screenshots/midi-maestro.png) |

### Your keyboard both ways: the song plays on your piano

MIDI now goes both ways. In the MIDI keyboard panel, open **Send to my keyboard** and pick the **output** (your piano),
the **channel** and, if you like, the **keyboard sound** (piano, electric piano, organ, strings… from the General MIDI
list). Then:

- **Click a track** to play it with your keyboard's own sound (its code becomes `# s "midi" # midichan 0`); click it again
  to go back to the studio sound. Maestro knows `s "midi"` too.
- **Clock and start/stop**: your keyboard's arpeggiator, drums or sequencer follow the song's tempo (24 pulses per beat)
  and start with **Play all** and stop with **Hush**.
- **Hush** also sends *All Notes Off*, so nothing keeps ringing on your piano. If you hear every note twice, turn off
  *Local Control* on your keyboard.

![Your keyboard and Tidal Studio talk both ways](docs/diagrams/midi-roundtrip.png)

![Send to my keyboard: output, channel, keyboard sound, clock and tracks](docs/screenshots/midi-out.png)

### Plug in, unplug: the audio recovers

Plugging in a keyboard, headphones or a USB audio device used to leave the studio silent. Now:

- The keyboard is **found by itself** when you plug it in (checked every 2 s) and you get a notice; when you unplug it,
  **the notes and the pedal you were holding are released** and the recording doesn't stretch them.
- Turning **Play sound** off, or switching keyboard or channel, stops what was ringing.
- Your keyboard plays on **its own channel in SuperDirt**, so it no longer changes the reverb or delay of `d12`.
- On a Mac the engine **no longer opens an audio input** (Tidal Studio doesn't record from the microphone), which was
  the usual cause of «Mismatched sample rates» when macOS switched the input to a new device.
- If the sound outputs change or the audio engine stops, a bar offers **Reconnect audio**, with the **output** you want
  (it is remembered). Only SuperCollider restarts: Tidal keeps your song and it plays again by itself.

![Reconnect audio after plugging something in](docs/screenshots/audio-bar.png)

### Save, export and share

- **GitHub**: save each version of your song as a commit in a repository of yours (`song.tidal`, `song.json`,
  `README.md`), browse the history and open any old version from My projects → GitHub.
- **Export**: download the song as a `.tidal` file, copy a **share link** (the whole song in the URL; opening it loads it
  as a new project), or **Export** what you hear to a WAV file in `recordings/` with the Export button: pick how many cycles, see how long one cycle and one full song pass last, and the app plays from the top, records exactly that and stops by itself (no manual start/stop).

  ![Export dialog](docs/screenshots/export.png)
- **My projects**: your songs are saved automatically; open or delete them from the folder button.

![GitHub: every save is a version](docs/screenshots/github-versions.png)

### Your songs on GitHub: remote paths, upload in bulk, start new songs there

- **A song opened from GitHub shows where it lives on GitHub**, `user/repo/songs/name`, in its tab and above the
  title, never a path on your computer, even if you also have a `.tidal` file with the same name. If that file is open
  too, it stays in its own tab. `Ctrl+S` / `⌘S` on a GitHub song saves a new version to GitHub.

![A song opened from GitHub shows its path on GitHub](docs/screenshots/github-remote-path.png)

- **Settings → GitHub** has two new things: «Create new songs directly on GitHub» and «Upload songs from my computer…».

![Settings → GitHub: create new songs there, or upload songs from your computer](docs/screenshots/github-settings.png)

- **Upload songs from my computer**: choose a folder, tick the `.tidal` / `.hs` files you want and upload them all at
  once. Each file becomes a song in `songs/<name>/` with its own commit (with its extra code, `let` and definitions).
  If the repository already has a song with that name, it is uploaded as `<name>-2`, so nothing gets overwritten.

![Choose a folder and tick the songs to upload](docs/screenshots/github-import.png)

- **Delete the local files after uploading them**: a file is only removed after GitHub confirmed the upload *and* the
  song read back from GitHub is identical, and only if you didn't change the file meanwhile. It goes to the Trash
  (Recycle Bin on Windows), so you can get it back. A tab that had that file open becomes the GitHub song.

![Every song uploaded, and the local copies moved to the Trash](docs/screenshots/github-import-done.png)

- **Create new songs directly on GitHub**: with this ticked, every new song, whatever you start from (blank, wizard,
  brainstorm, a course, a MIDI or audio file…), is created in your repository as soon as it has its first track.

![A new song created on GitHub as soon as it has a track](docs/screenshots/github-create-new.png)

### Lock what you like: Maestro can't change it

Under each track, the lock button opens a row of chips: lock the **whole track** or just a part of it: **Rhythm**,
**Notes**, **Sound**, **Effects** or **Mix**. The lock next to the BPM locks the tempo. Maestro, ideas, options and
courses can't change what you locked: the app checks every proposal before applying it, and the server drops anything
that touches a fully locked track or the BPM before you even see it. You can still edit everything by hand: a lock
protects your decision from automatic changes, not from you. If the song changed while Maestro was thinking, its
proposal arrives as an option instead of being applied.

![Locks: the whole kick, and only the rhythm and sound of the claps](docs/screenshots/locks.png)

![Options that touched the locked kick or the BPM were dropped](docs/screenshots/options-locked.png)

### Blind A/B: your ear is the judge

On Maestro's options card, press **Blind**: names and code are hidden, the options are shuffled as X, Y, Z and you vote
by ear only (keys 1-4 to switch, an optional reason). Then Maestro tells you which one it was. Every vote, every option
you pick and every pick you undo is stored **on your computer** (code and context, never audio). The ear button in the
top bar opens **Listening**: your counts, a **baseline** rating (1-5 per genre and what is missing, to measure whether
each release sounds better) and **Export JSONL**, a clean dataset to train a model of your own one day.

![Blind A/B: hidden options, vote by ear](docs/screenshots/blind-ab.png)

![After the vote, Maestro tells you which one it was](docs/screenshots/blind-ab-result.png)

![Listening: baseline ratings and your dataset](docs/screenshots/listen.png)

### RAG monitor: see which layer answered

**Token savings (0.32.1).** The headline is total LLM savings in tokens; every box says which part goes with the LLM (red) and which without (green), and the History has one column per layer. `~` marks estimates.

![Token savings in the Monitor](docs/screenshots/token-savings.png)

Maestro now works in layers, from the cheapest to the most expensive: **local rules** (answers from your own data with
no AI, like «which of my songs use supersaw?»), the **song index** (a read-only SQLite copy of your saved songs, with
full-text search), **your library**, **skills**, the **LLM** only for creative or ambiguous work, and **validation**
(locks). The monitor button in the top bar draws them as a live diagram: each request lights up its path with the
time, hits, tokens and cache of every layer, plus the share of requests answered without the LLM. Click a layer to see
what it does and its detail. Below it, **Router limits** sets max tokens, options at most, tracks from your songs used
as context, the confidence a local answer needs, the AI timeout and which layers are on, without touching
`config.json`.

![RAG monitor: the path of a request through Maestro's layers](docs/screenshots/rag-monitor.png)

![A request answered by local rules, and the router limits](docs/screenshots/rag-limits.png)

The song stays in your browser (and in your `.tidal` files or GitHub): the index is only a copy, rebuilt from your
songs, in `maestro-data/` next to the app.

### The score: your song's melody, chords and bass as sheet music

Every song now has two forms that travel together: the `.tidal` code and a **MusicXML score** (`.musicxml`, the
standard format MuseScore, Sibelius, Finale or Dorico open). The score holds the **melody, chords and bass**; rhythm
grooves and effects stay in Tidal. It is **Maestro's composition notebook**: when you ask for a melody it first writes
the notes in the score (a motif, its answer, a climax and a cadence, bar by bar) and the app translates them to Tidal,
one bar per cycle. In a [plan](#big-requests-maestro-makes-a-plan-and-goes-step-by-step) each step adds its section to
the same score. Tracks that come from the score show a **score** badge.

The **Score** button in the top bar shows each part as a piano roll, with the notes as text, and lets you **Download
.musicxml** to open it in MuseScore, change it, and **Import** it back: the tracks are regenerated. The score is also
saved next to your file (`song.tidal` + `song.musicxml`), in GitHub (`song.musicxml` next to `song.tidal`) and in the
song index.

![Maestro writes a melody and a bass in the score](docs/screenshots/score-maestro.png)

![The Score dialog: each part as a piano roll, ready for MuseScore](docs/screenshots/score.png)

If you edit by hand a track that comes from the score, the app asks: **Send to the score** (the notes are read back
from your code) or **Keep it as free code** (the score stops changing it and Maestro treats it as plain Tidal). Code
with Tidal tricks that don't fit a score (`every`, `jux`, `|+`…) can only be free code.

![You changed a score track by hand: send it to the score or keep it as free code](docs/screenshots/score-edited.png)

Maestro only applies its changes directly if none of the tracks it touched changed while it was thinking (each track
has its own fingerprint); otherwise they arrive as an option.

**Another version** in the courses: on a step with a melody, bass or chords track, press **Another version** for three
new takes of that track, written with motif-and-development melodies, anticipating basses and new chord voicings. The
rest of your song stays frozen: listen to them over it and pick one.

![Another version: three new bass lines over the rest of the song](docs/screenshots/course-another-version.png)

### Sound Lab: sounds that learn

The **Sound Lab** (flask button in the top bar) teaches the studio how each sound actually *sounds*, so Maestro and
the instrument picker choose by sound, not just by name.

**Analyze.** Only when you ask, and all on your computer, it measures the attack, the decay, how bright it is, its
pitch and how noisy it is. Choose what to analyze: the instrument library you downloaded, your own sounds and downloads
(Freesound, packs, Maestro's), the built-in Dirt-Samples, the stems of songs you imported, and **bought packs** (add
their folder: they are measured for you but never leave your computer or go into shared data). WAV files need nothing
extra; mp3, ogg, flac or aiff use the audio tools. Every sound has one of **four states**: in the catalog, downloaded,
loaded in SuperDirt and **plays**. Maestro only suggests sounds that play.

![Sound Lab: measure your sounds and see how many play](docs/screenshots/soundlab-analyze.png)

**Recipes.** Fourteen sound recipes (lo-fi keys, dub stab, 808 sub, acid saw, FM bell, vinyl kick…) as ready Tidal
code: listen, add one as a new track, or **combine two**: *layer* (both at once), *blend* (the sound of one with the
effects of the other) or *in between* (the effects halfway). Save the result to **My recipes**; Maestro knows them and
can combine recipes itself when you ask for a new sound.

![Recipes: combine lo-fi keys and dub stab into a new sound](docs/screenshots/soundlab-recipes.png)

**Pick sounds by ear.** Select a sound's name in a track: the replace card now shows the state of each option and a
**Compare the best 3 by ear** button. You get four cards on the same phrase of your track (yours plus the 3 best
matches that already play), each described in words («percussive attack, dark, note c2»). Pick one and the studio
**learns from your choice** without any AI: next time that role in that genre ranks your favourites higher.

![The replace card with the four states of each sound](docs/screenshots/picker-states.png)

![Compare the best 3 by ear: your sound and three that already play](docs/screenshots/compare-sounds.png)

**Learning.** Turn on the optional **automatic critic** (off by default): every option Maestro gives you shows a score
for groove, harmony and form plus a one-line hint, so you know what to listen for. Choose how often Maestro asks you
concrete questions (never, sometimes, often), and see what the studio has learned from your picks.

![Learning: critic, questions and what the studio has learned](docs/screenshots/soundlab-learning.png)

![The critic on Maestro's options: groove, harmony and form](docs/screenshots/critic.png)

**CLaMP 3 (experimental, optional).** From the Learning tab you can install [CLaMP 3](https://github.com/sanderwood/clamp3)
into the audio tools. It finds which of your songs of a genre sound most like the one you're making and gives them to
Maestro as examples. It turns itself on per genre once that genre has 10 or more of your songs (you can change the
number); with fewer, Maestro keeps using text search and the sound measures. Bought packs never go in. It is new and
has not been tested on many machines yet: if it fails, everything else works without it.

### And also

- **Your progress**: the code and music concepts you have already used.
- **Components to add** and **code always visible and editable**.
- **English and Spanish**: switch with the EN/ES button in the top bar. Maestro answers in the chosen language.
- **Any AI**: an OpenAI-compatible endpoint (OpenAI, OpenRouter, Groq, DeepSeek, Mistral, Ollama, LM Studio…)
  or Claude (Anthropic). It also works without AI: button-guided flow, explanations and local ideas.
- **macOS, Windows and Linux**: the installer detects your system.

## What's new, version by version

Each version has its installers for Mac, Windows and Linux on the [releases page](https://github.com/vsalesa/tidal-studio/releases).

| Version | What's new |
|---|---|
| **0.25.3** | Every setting applies the moment you press **Save**, without restarting the app: limits, number of tracks (the sound restarts on its own), the GitHub token used for updates and plugins, and the memory backup on GitHub as soon as you turn it on. |
| **0.26.0** | **Measure first.** Every Maestro request now leaves a row in a persistent ledger (`data/executions/executions.db`, included in the automatic backups): which layer answered, time, number of AI calls and the real tokens (in, out, cached). `GET /api/ledger` returns the per-version baseline (share answered without AI, tokens per AI answer, p50/p95 latency) so each release can be compared with the last one. Kept for 365 days by default (Settings → Limits). |
| **0.26.1** | **Real time and Export.** The [Timeline](#timeline-when-each-sound-plays) shows real time (mm:ss) under each bar. The **Record** button is now **Export**: choose the number of cycles, see how long one cycle and one full song pass last, and the file is generated automatically (start from cycle 0, stops by itself). |
| **0.26.2** | **History in the Monitor.** The RAG monitor has a new *History (token ledger)* section that reads the persistent ledger: per-version baseline (requests, share answered without AI, tokens per AI answer, cache, p50/p95) and the latest saved requests with their real tokens. |
| **0.26.3** | **More detail in the Monitor.** Click a request and the layer that answered opens by itself: for what was solved *without the LLM* you now see the rule that fired, the source (song index or memory), the confidence against the minimum, the number of results and the text it returned; the song-index layer also lists what it found. Requests solved without AI are tagged "no AI". |
| **0.27.0** | **Retrieve better, send less.** Measured first: the retrieval gold set grew to 98 queries (16 new in-domain, 15 off-topic, 7 follow-ups like "now slower") and `tools/knowledge_bench.py` now reports Recall@5 and MRR. Results against 0.26.3 on the same set: Recall@5 and coverage unchanged (90.4% / 95.9%), while off-topic messages that still carried skill text dropped from 59% to 18% (about 1,040 fewer skill tokens per such message). What changed: (1) an absolute score floor (Settings → Limits) — if nothing matches well *and* the message has no musical vocabulary, no skill text is sent; (2) each indexed section carries a deterministic "skill · heading path" header; (3) your memories and similar cases now live in their own private FTS5 index and are picked by relevance to what you ask within a token budget (before: the 12 most recent), the ones for this song/course always included; (4) the Monitor shows a **retrieval trace** for every request — parser rule, memories and cases picked (and why), skill sections with score and what the floor dropped, web-lookup cache hits, prompt-cache tokens reused vs new, LLM calls — and History shows it too (click a row) plus the p95 of the local path (target < 50 ms). The ledger stores the retrieved ids. |
| **0.27.1** | **Drill-down in the Monitor.** The retrieval trace is now a connected flow of boxes (Parser → Context → Memories → Cases → Query analysis → Search & floor → Sections sent → Caches → LLM). Click a box for its detail; click a section for why it was picked: BM25 per message, song-context share, role/genre multipliers, matched terms, the text sent and its parent context. *Search & floor* lists what was found but dropped, with the reason. Also fixes memory/case edits of the same length not being reindexed. |
| **0.27.2** | **Exact commands without the AI.** "Set the tempo to 100" and "remove track d3" (Spanish or English) are now applied locally with 0 AI calls, respecting locks, and can be undone like any change. This closes the 0.27 gate item that was missing ("exact commands use 0 Claude calls"). The Monitor gets a stacked bar of who answered the latest requests (exact command / local rules / LLM) and labels these rules. |
| **0.28.0** | **Local gateway.** One intent contract (`speech_act`, `intents`, evidence, confidence) and one order of resolution, cheapest first: exact-command parser (0 cost), then an optional **local model** (Qwen2.5-1.5B through `llama-server`, bound to 127.0.0.1, lazy-loaded, unloaded when idle) and only then the normal skills + Claude flow. The local model only acts alone when there is a single exact command, confidence ≥ 0.8 and its evidence appears literally in your message; anything else, or a timeout, falls back to the normal flow. **Settings → Local model** has one on/off switch and a status panel (state, size, device, load time, last latency, speed, calls understood/failed/timed out); the Monitor gets a «Local model» box with the contract it produced. New `tools/intent_bench.py` + 40-case gold set (gate: 0 false executions, precision ≥ 99 %, p95 ≤ 3 s). The installer does not bundle the model yet: `packaging/common/fetch_localmodel.sh` downloads it with pinned SHA-256 once the hashes are pinned. |
| **0.28.1** | **Imported songs are no longer shortened.** MIDI import can now convert the whole song (new "Whole song" choice, up to 256 bars; before it stopped at 16 and defaulted to 4). MusicXML import expands repeats and 1st/2nd endings, keeps every voice (extra voices become their own parts, e.g. a piano's left hand) and respects time-signature changes. |
| **0.29.0** | **Hybrid capabilities.** Simple requests like “make a salsa bass in D minor”, “add a reggaeton beat” or “jazz chords” (8 genres, Spanish or English) are now **built locally** from genre templates, with 0 AI calls, respecting locks and free tracks, and undoable. If you add “more interesting”, the AI is called once with a tiny prompt to fill only **2 creative gaps** (a passing note and the ending); the host validates that only those gaps change and within ±12 semitones, and falls back to defaults if the AI fails. **Settings → Capabilities** shows how many were built per capability and the local / hybrid / default / blocked split; the Monitor gets a «Capability» box with genre, key, resolved parts, filled gaps and tokens. `tools/capability_bench.py`: 24/24 capability × genre requests complete locally (≥ 2,300 prompt tokens avoided each, a lower bound). The blind A/B listening gate is Victor's. |
| **0.30.0** | **Learning Lab.** What Maestro learns about you now waits for your decision in **Memory → Learning Lab**: a funnel graphic (things you said or picked → candidates → approved / discarded / merged), every candidate with its **evidence** (the messages or picks it came from), one-click Approve / Discard / Edit, and **near-duplicate memories are merged** (automatically when almost identical, or on a «Look alike: merge them?» suggestion that can be undone from the Log). Gate: **nothing is activated without your approval**: «Approve what's very clear by itself» is now **off by default** (you can still turn it on in Memory → Settings). |
| **0.31.0** | **Private data repository.** **Settings → Private data repository** saves your memory (memories, cases, styles), the Learning Lab (candidates and their evidence), your executions (off by default) and the version of Maestro's prompts into **your own private GitHub repository**, so you can get everything back on another computer. A four-step graphic shows the flow (it is private → snapshot → upload → restore) and a bar per area compares what you have here with what is in the repository. **Before every upload it asks GitHub whether the repository is private; if it isn't, nothing is uploaded.** Settings and tokens are never uploaded. Restore has a preview first and never deletes or overwrites what you already have; restored candidates come back as candidates, never approved. |
| **0.32.0** | **Whole songs, always.** Every utility that imports music files now brings the *complete* song, with no length cap: MIDI (no 4/16/256-bar window, up to 32 MB), MusicXML (repeats, endings, all voices, meter changes), audio import (up to 400 MB), loops (the whole file is analysed, not the first 2 minutes) and the real-drummer examples (the Settings → Limits "bars of a real drummer example" cap is gone). A status bar shows how much of the song was imported. **Generate from my MIDI** no longer forces a style: the new default, **No style**, gives your MIDI as is (all tracks, all bars); pick a style only if you want it rewritten. |
| **0.32.1** | **Token savings, measured in tokens.** The Monitor's headline is now **total LLM savings**: tokens avoided ÷ (tokens sent + tokens avoided), where avoided = skill chunks trimmed (whole skills minus the chunks sent) + local answers valued at your average AI answer (estimates are marked **~**; sent tokens are the real ones from the provider). A graphic panel compares sent vs avoided and the cumulative total per day. **Calls without the LLM** stays as a plain count, never as savings. Every box (layers and the step-by-step trace) says which part goes **with the LLM** and which **without**, and the History table has one column per layer (rules, index, library, skills, LLM). |
| **0.33.0** | **The app manages the local model.** Settings → Local model now detects your computer (Apple Silicon/Metal, NVIDIA/CUDA or no GPU, RAM, CPU threads) and tells you whether to turn the model on: recommended with a GPU, not recommended without one or with little RAM. One **Install** button downloads the engine (llama.cpp release pinned, checked against the SHA-256 GitHub publishes) and the model (SHA-256 pinned in `localmodel.lock`) with a progress bar, resume and cancel, then starts it by itself; a failed hash deletes the download. Nothing installs without your click. ![Install the local model](docs/screenshots/local-model-install.png) The **Monitor** now shows the local model as its own layer (green, «Local model (free)») apart from the paid LLM: its tokens are free, are not counted as LLM spend and add to the total savings (new «free tokens» figure and a green segment in the savings bar, plus a column in the per-layer history). ![Monitor: local model layer](docs/screenshots/monitor-local-model.png) |
| **0.34.0** | **Vulnerability analysis and LLM security.** A new `Security` workflow (pull requests, main, every Monday; outside the installers workflow, so releases stay fast) runs CodeQL (Python + JS), Bandit, OSV-Scanner (OSV.dev), Trivy (CVEs, secrets, misconfiguration) and OpenSSF Scorecard, plus Dependabot for the actions. Inside the app, **what the model writes can't hurt your computer**: Tidal code goes through a deny-list filter (`:!` GHCi commands, `import`, `System.*`, files, network, processes, Template Haskell) when the reply is read and again right before GHCi; imported MIDI/audio metadata, song and track names and memory are wrapped as *data* (invisible/bidi characters and fake system tags removed) and the system prompt says they never contain orders. A prompt-injection corpus runs in CI. The first full audit also fixed: Host-header check against DNS rebinding, `config.json` (keys, tokens) now mode 0600, MusicXML entity bombs rejected, SHA-1 marked non-security, a warning when you use `--allow-remote`. Settings → **Security** shows the AI guards with live counters and the latest scan result. See `SECURITY.md`. ![Security panel](docs/screenshots/security.png) |
| **0.34.4** | **Audio output panel.** A speaker button in the header (green/amber/red dot) and Settings → *Audio output* show the output in use, the sample rate and every output detected, let you pick another one and restart audio by hand, even when automatic detection doesn't fire. The automatic popup stays and can be switched off. ![Audio panel](docs/screenshots/audio-panel.png) |
| **0.34.5** | **Header cleanup.** The redundant speaker button next to the Library button is gone (it opened the same Library); the Instruments library is one click away inside the Library. One audio button remains: the audio output panel. |
| **0.34.6** | **Safer library paths.** Loops, sounds, photos and instruments can no longer be read or written outside their own data folder (a shared helper resolves and checks every path). Nothing changes in how you use them. |
| **0.34.7** | **Imported files are validated.** Audio imports check the real file header, not just the extension; instrument zips with executables or escaping paths are rejected, and more data folders are confined by a shared path helper. |
| **0.34.8** | **Choose where songs are saved, rename and move them.** File → *Where it is saved and rename…* shows where the song lives on this computer and on GitHub; you can rename a song already on GitHub (one commit, history kept, nothing overwritten), change the GitHub repository/branch/folder, move a song to the new place and change the local songs folder. ![Where it is saved](docs/screenshots/locations.png) |
| **0.34.9** | **Maestro's answers are checked in 3 stages before you see them.** (1) *Shape*: valid JSON, repaired or re-asked. (2) *Reality*: only real Tidal/SuperDirt parameters, sane ranges, no invented links or downloads, well-closed code (doubtful bits are re-asked once or fixed). (3) *Safe formatting*: the AI can use **bold**, *italics*, lists, `code` and links; they become HTML through a strict allowlist and everything else is stripped. The Monitor shows the three stages with counters. |
| **0.34.10** | **Audio restart loop fix.** "Reconnect audio" no longer kills an engine start in progress (it made the audio restart over and over); the audio panel shows "starting" and disables its buttons while booting; the list of outputs survives restarts and is also read from macOS. |
| **0.34.11** | **The local model uses your GPU and shows its real speed.** The engine is chosen per system (Metal on Apple Silicon; the Vulkan build for NVIDIA/AMD/Intel GPUs on Windows and Linux x64/arm64; CPU otherwise, with fallback) and all layers go to the GPU. Settings → Maestro local model shows the real device and the speed from llama-server's own timings (writing and prompt-reading tok/s). |
| **0.35.0** | **Maestro's latency, measured.** Time to first sign of life (TTFT) and writing speed per request for every streaming provider (Claude Code, Anthropic, OpenAI-compatible, local model); no streaming = «no data», never 0. The Monitor is now in tabs without scrolling (Layers · Trace · Latency · History · Limits) with a per-request bar (wait · reasoning · writing) and p50/p95 per provider and version. ![Monitor latency](docs/screenshots/monitor-latency.png) |
| **0.35.1** | **Themes.** 152 looks in Settings › Look (colors, typeface, corners, button shape, borders, icon stroke) with the same layout, top bar, music icons and instrument photos; Partitura stays the default. Generated from design-system tokens, contrast-checked, with bundled free fonts that work offline. Also announced here: Settings, library and skills in tabs with search and no scrolling (PR #143). |
| **0.35.2** | **Goodput: how many Maestro answers arrive on time.** New card in Monitor → Latency with the % of AI requests on time (first sign of life within the start target AND the whole answer within the finish target; cancelled = not on time), per provider and per day. Both targets are editable in Settings → Limits (provisional until 2 weeks of data). ![Goodput in the Monitor](docs/screenshots/monitor-latency.png) |
| **0.36.0** | **Settings in 10 tabs, a 3-tab Library, paged lists, Skills in tabs and Limits sub-tabs, with no scrolling, and the main screen without scroll (paged catalog, tracks and ideas). Agent network (off by default).** A no-AI router sends clear requests to specialists with short prompts and their own engine (free local model first, then Claude Haiku/Sonnet or your model), with five rule-based directors and Maestro as general director and fallback. You report what is wrong and Maestro finds who did it; repeated failures become proposals to change an engine. Settings → Agents (check, presets, per-role engines, learning thresholds, quality charts) and a quality card in the Monitor. |
| **0.36.1** | **Fix: Maestro no longer answers “Tempo set to 120 BPM” to almost any request.** With the free local model on, a small model forced to fill a JSON contract often guessed “set the tempo to 120”, and the app trusted it. Now the local model can only change the tempo when your message mentions tempo/BPM and has the number in it, and only remove a track you named; anything else goes to Maestro as usual. Maestro's own examples also stopped teaching it to send `bpm: 120` with every change, so the tempo stays where you left it unless you ask. Also: the Monitor's Latency and History tables are paged with arrows, so the whole Monitor fits a 1366×768 screen without scrolling; song tabs are no longer squeezed under the top bar; and Settings → Look shows each theme's design-system name (unofficial look-alikes, no logos), with borderless components. Courses open as a list plus detail and concepts are paged, so nothing gets clipped. |
| **0.38.0** | **Foundations.** Maestro works the same with any provider (Settings → Models per role, context-aware prompts, structured JSON, HTTP retries and cancel); components and actions come from registries, rendered through A2UI, with a Components status view; Maestro can answer with a [mix card](#a-mix-card-maestro-builds-for-you); [every A/B option has its own volume and Match loudness](#volume-for-every-option-and-match-loudness); and [songs from older versions are updated on load](#songs-from-older-versions-are-updated-when-you-open-them) with a backup and Undo. |
| **0.38.2** | **More orders answered without AI.** Maestro now handles in plain rules, with no Claude call, muting, unmuting and solo of a track, reverb, delay and brightness up or down by a fixed step, relative tempo ("a bit faster") and picking option A to D; when in doubt it declines and asks the model as before. Volume orders are stricter, so a message asking for more than volume goes to the model. The AI usage export now splits Claude's output into estimated Tidal code and text tokens, and the Monitor and the usage panel name the rule that answered each order. ![Maestro AI usage](docs/screenshots/ai-usage-export.png) |
| **0.38.1** | **Export Maestro's AI usage.** **Settings → Private backup → Maestro AI usage** bundles what each path did (rules without AI, the free local model, paid Claude) with tokens, timings, validation failures, fallbacks and each role's acceptance into `ai-usage/` files (`requests.jsonl`, `agent-events.jsonl`, `summary.json`, `SUMMARY.md`, `FORMAT.md`), ready to hand to Claude so it can tune Maestro to use the local model more. A four-step graphic shows gather → clean → files → private repo, a bar shows the share per path, and a table lists roles that could move to the local model. Keys and emails are removed; you can leave out the message text. Save to a folder or push to your private data repository (it checks it is private first). ![Maestro AI usage](docs/screenshots/ai-usage-export.png) |
| **0.38.4** | **Maestro Autotune.** Maestro tunes its own settings to use the paid AI less (rules first, then the local model, then Claude): modes, interruptions, frequency, parameter versions with impact, a health chart, recipes and a cache from your usage, and a safety gate with frozen goals and undo. Also: rename a song by double-clicking its path, six Sonic Pi themes, and all screenshots retaken. ![Autotune health](docs/screenshots/autotune-health.png) |
| **0.37.0** | **Export to WAV with a computed fade-out** over the last seconds; Automatic only fades the real tail, never the music. |
| **0.36.9** | **Piano keys keep their border in the instrument library.** The keys of the library keyboard had lost their outline in the flat look; they have it again in every theme. |
| **0.36.8** | **Same colour for every header button.** MIDI keyboard, Export and Hush used a fixed green; they now use the same theme-tinted fill as File and Genre courses in every theme. New project, File, Genre courses, Listen, help and the update link follow the theme too, and the effects switch uses the theme colour. |
| **0.36.7** | **Agents tab shows the network.** Settings → Agents has a Network tab with the network map and each specialist's engine, and you can start the local model from there. |
| **0.36.6** | **Export and Hush follow the theme, and the header has no staff lines.** Both buttons now look like the MIDI button in every theme, Partitura included (no fixed red). The staff lines behind the header are hidden by default in all themes; you can show them in Settings → Look. The MIDI keyboard button now sits with File, New project and Genre courses, and the icons are evenly spaced. |
| **0.36.5** | **Piano keys keep their borders.** The flat look of 0.36.4 had removed the borders between the keys of the MIDI piano in themes. They are back in every theme; the piano is the one exception to the borderless look. |
| **0.36.4** | **Flat look.** The soft glows from 0.36.3 are gone: no borders and no permanent shadows. Buttons, fields and selected items use a light fill of the theme colour, and hovering gives a stronger shade (no border on hover either). Only floating windows keep a shadow. |
| **0.36.3** | **Softer UI.** Borders became a soft glow in the theme colour (tabs, side menus, panels), with a clearer shadow on buttons and selectors. Instruments have no box. The header staff lines are optional (Settings → Look). The MIDI window has no coloured line over the piano. The local model is one box (engine + model). Instrument categories are paged and “Add your own instruments” and “Synth engines” are always visible. Settings → AI & models has collapsible sections and the Test connection / Diagnostics buttons never scroll away. Changing theme no longer animates shapes. |
| **0.36.2** | **Short checkbox labels with an ⓘ button, and a MIDI window that follows your theme.** About 30 checkboxes across the app now have a short label; the long explanation moved into an ⓘ button that opens on hover or click. Checkboxes inside windows no longer stretch or sit on top of other controls. The MIDI keyboard window lost its coloured top line and takes the colours, border and shadow of the theme you picked (keys stay black and white in dark themes). Also: the code palette's “All” level shows every component, grouped with pills and paged with arrows. |
| **0.25.2** | Fixes: with more than 12 tracks set in Settings → Limits → Tracks, Maestro, the wizard, style recipes and shared links can now use them too (they were still stopping at d12), and the live highlighting in the Code view stays aligned with the code when you scroll (also in the Mac app). |
| **0.25.1** | [How many tracks](#how-many-tracks-12-by-default-up-to-32): the number of tracks is a setting (Settings → Limits → Tracks, 12 by default, up to 64); the TidalCycles boot file and the SuperDirt orbits are generated from it, with what each extra track costs in CPU. [Every limit, configurable](#every-limit-configurable): the other 30 caps (Maestro context, file sizes, sound, songs, undo) in Settings → Limits, with their defaults and reset. |
| **0.25.0** | [Your data, safe across updates](#your-data-safe-across-updates): your songs, memory and settings live in their own folder outside the program, a verified backup before every update with **Restore** in Settings → Storage, and every song also saved as files that bring «My projects» back if the window loses them. |
| **0.24.0** | [Short answers, result first](#short-answers-the-result-first): Maestro thinks and writes less by default (about 83% fewer output tokens and 3.5× faster with Sonnet 4.6), the Claude subscription runs with thinking effort low, and **Detailed** answers are one setting away. |
| **0.23.0** | [Save Maestro's options as styles, for real](#maestro-remembers-you-memory-your-styles-and-musical-cases): ask «save the other three as styles», «A and C» or «all» and they are saved (right away and without AI when it's clear which), or press **Save as a style** on any option card; the confirmation is written by the app with what was really saved, so Maestro can no longer say «saved» when nothing was. |
| **0.22.0** | [Effects, the same in every view](#blocks-view-and-live-highlighting): one chip per effect with an on/off switch and the same editor (slider, value, remove) in Tracks, Blocks and Code, **+ effect** everywhere, and the editor in the light Partitura look. |
| **0.21.0** | [Six more included skills and a persistent skills index](#skills-and-plugins): sections with their parent and exceptions, ES/EN music vocabulary, provenance and quarantine in the panel, rebuild button, Maestro independent of your global Claude Code; and your own sound changes and repeated option picks become memory candidates. |
| **0.20.0** | [Skills à la carte](#skills-and-plugins): only the sections of each skill that fit your message (local search, no AI), a short catalog, the always-loaded route by parts, extra sections on demand, and the RAG monitor shows the skill characters sent vs whole (about 55% fewer). |
| **0.19.0** | [Memory synced with GitHub](#maestro-remembers-you-memory-your-styles-and-musical-cases): both ways, so on a new computer your memories, styles and cases come back by themselves; deletions travel both ways; each item shows whether it's on GitHub; **Compare with GitHub**; automatic retries; and bring **someone else's memory** from their repository link (to your inbox). |
| **0.18.0** | Maestro v2, fifth step: [memory and styles](#maestro-remembers-you-memory-your-styles-and-musical-cases). Memory by scope (song, course, genre, always) from the chat and from your picks by ear, with a validation layer (clear ones approved by themselves, doubtful ones to an inbox), a log where every change can be undone, **My styles** (groove, roles, instruments and tempo, not notes) used as inspiration, transformation or literal copy and shared through GitHub, musical cases Maestro learns from, automatic GitHub backup of what's approved and a storage panel. |
| **0.17.0** | Maestro v2, fourth step: [genres](#four-new-genres-cumbia-variants-and-the-songs-form). Four new courses (reggae & dub, boom bap, afrobeat, bachata in beta), cumbia variants chosen before the rhythm (Colombian, sonidera, villera, chicha), the course's form as sections in the score and the `.musicxml`, choose a sound by ear inside any course (learned per genre), a warning for sounds that don't play yet, and real drummers for reggae, boom bap and afrobeat. |
| **0.16.0** | Maestro v2, third step: [sounds that learn](#sound-lab-sounds-that-learn). A Sound Lab that measures your sounds on demand (library, downloads, built-in, imported stems and bought packs kept local); four states per sound so Maestro only suggests what plays; 14 sound recipes you and Maestro can combine (layer, blend, in between); **Compare the best 3 by ear** on the same phrase, and the ranking learns from your picks; optional automatic critic (groove, harmony, form); configurable questions; experimental CLaMP 3 add-on, on per genre at 10+ songs. |
| **0.15.0** | Maestro v2, second step: [the score](#the-score-your-songs-melody-chords-and-bass-as-sheet-music). Every song is `.tidal` + `.musicxml` (MuseScore-ready) in the app, on disk, on GitHub and in the index; Maestro composes melody, chords and bass in the score and the app translates them to Tidal, also step by step in plans; hand edits ask «send to the score» or «keep as free code»; smarter melodies (motif, answer, climax, cadence); **Another version** on course steps; per-track fingerprints for Maestro's changes. |
| **0.14.0** | Maestro v2, first step: [lock](#lock-what-you-like-maestro-cant-change-it) a whole track or just its rhythm, notes, sound, effects or mix, and the BPM; [blind A/B](#blind-ab-your-ear-is-the-judge) with every vote stored as an exportable dataset, plus baseline ratings per genre; and a [live RAG monitor](#rag-monitor-see-which-layer-answered) of Maestro's layers with configurable limits, local answers without AI and a read-only SQLite index of your songs. |
| **0.13.1** | [Your songs on GitHub](#your-songs-on-github-remote-paths-upload-in-bulk-start-new-songs-there): a song opened from GitHub shows its GitHub path, never a local one; upload many `.tidal` files at once from Settings, optionally deleting the local copies (to the Trash, only after a verified upload); and an option to create every new song directly on GitHub. |
| **0.13.0** | [MIDI both ways](#your-keyboard-both-ways-the-song-plays-on-your-piano): tracks play on your keyboard, clock and start/stop, keyboard sound, All Notes Off. [Audio that recovers](#plug-in-unplug-the-audio-recovers): keyboards found when plugged in, held notes released when unplugged, Reconnect audio with your output, no audio input on Mac. [One library for every sound](#one-library-for-every-sound): built-in and downloaded sounds in one list. [Replace a sound](#replace-a-sound-by-selecting-its-name) by selecting its name: similar sounds, search, listen first. |
| **0.12.1** | Fix: saving songs to a [GitHub](#github) repository you just created empty (no README) no longer fails with «409: the repository is empty»; the repository field also accepts a pasted GitHub URL. |
| **0.12.0** | [Play your MIDI keyboard](#play-your-midi-keyboard-it-sounds-and-turns-into-tidal-code): your USB piano sounds with any instrument and what you play becomes Tidal tracks (left and right hand), recorded in time with your song; Maestro explains it and suggests how to continue. |
| **0.11.0** | [Tidal Studio updates itself](#tidal-studio-updates-itself): it tells you about new versions, downloads and verifies the installer for your computer and installs it with one click. |
| **0.10.0** | [Plan step by step](#big-requests-maestro-makes-a-plan-and-goes-step-by-step): for big requests Maestro shows a plan first and does it step by step, saving each step, so a timeout no longer loses work; a Cancel button (or Esc) stops what you sent; the AI is only cut off when it goes silent, and Maestro caches its instructions, skills and sound searches. [Generate from your MIDI](#generate-from-your-midi-in-any-style) in 11 styles, keeping your melody, chords, bass or drums. [Songs in tabs](#several-songs-open-at-once-in-tabs), opening and closing `.tidal` files from your disk next to GitHub. [Genre courses](#genre-courses) with a real drummer to hear in nine styles and Latin styles learned from real songs. [Audio import](#import-a-song-as-a-starting-point) separates instruments with MSST (SCNet XL) plus Demucs for the bass. [Maestro sees new downloads](#maestro-downloads-the-sounds-it-needs) right away: your library is read from disk with every message. |
| **0.9.1** | [Tidal Studio route](#plugins): Maestro loads `mc-tidal-studio`, the skills route of your composition plugin made for this app, with every message, plus the genre skill that best fits. |
| **0.9.0** | [Instrument library](#instrument-library-600-specific-instruments): 600+ specific instruments with photos, pre-listen and your own SoundFonts, new synth engines (Mi-UGens, Surge XT, Vital), Latin courses that follow your composition plugin with real instruments, and plugins that update themselves. |
| **0.8.0** | [Long loops library](#long-loops-a-library-that-knows-what-to-do-with-them): drop loops, folders or a zip; tempo, bars, key and hits are detected and you get code that fits your song, with variations. |
| **0.7.0** | [Import a song](#import-a-song-as-a-starting-point) (MIDI, or audio with optional tools) as the starting point for a new one. |
| **0.6.0** | [Maestro downloads the sounds it needs](#maestro-downloads-the-sounds-it-needs) from free sample packs and Freesound. |
| **0.5.0** | [Open and save Tidal files](#open-and-save-tidal-files): a File menu for any `.tidal` / `.hs`, with native dialogs. |
| **0.4.1** | [Each track shows its mix](#mix-tab) (volume and EQ) in Tracks and Blocks. |
| **0.4.0** | [Hear Maestro's options and pick one](#hear-maestros-options-and-pick-one), the [Timeline](#timeline-when-each-sound-plays), [effects on/off](#blocks-view-and-live-highlighting) and old errors that clear by themselves. |
| **0.3.0** | [A real app](#a-real-app-on-your-computer) for Mac, Windows and Linux; [AI detection and Diagnostics](#connect-your-ai-with-automatic-detection-and-diagnostics); [how Maestro decides and its reasoning](#how-maestro-decides-and-its-reasoning); [plugins](#skills-and-plugins). |
| **0.2.0 and before** | Wizard, brainstorm, genre courses, Blocks, Mix, instruments, sample library, skills, GitHub versions and the tutorial. |

## Installation (once)

### Easiest: the all-in-one Mac installer

Download `TidalStudio-…-macOS-AppleSilicon.pkg` from the
[latest release](https://github.com/vsalesa/tidal-studio/releases/latest) and double-click it. It contains
everything (TidalCycles with its own Haskell, SuperCollider, SuperDirt and its sounds, Python) and **downloads nothing**
while installing. Then open **Tidal Studio** from Applications.

Tidal Studio is a real Mac app: it opens in its own window (with its Dock icon and menu bar), starts SuperCollider,
SuperDirt and Tidal in the background with **no Terminal window**, and stops all of them when you quit (⌘Q or close
the window). If something goes wrong it shows the log, which is also in `~/Library/Logs/Tidal Studio/studio.log`.
**View → Open in Web Browser** opens the same studio in your browser.

It is not signed with an Apple Developer ID yet, so the first time macOS blocks it: open
**System Settings → Privacy & Security**, press **Open Anyway** and run the `.pkg` again.
It installs the engine in `/Users/Shared/TidalStudio` (about 3 GB) and leaves any SuperCollider, Haskell or Python you
already have untouched. How it is built: [packaging/README.md](packaging/README.md).

### Windows: the all-in-one installer

Download `TidalStudio-…-Windows-x64-Setup.exe` from the
[latest release](https://github.com/vsalesa/tidal-studio/releases/latest) and run it. It also has everything inside and
installs to `C:\TidalStudio`. Open **Tidal Studio** from the Start menu or the desktop: the studio opens in its own
window (Microsoft Edge in app mode, with no tabs or address bar) and **no console**, and closing that window stops
SuperCollider and Tidal. It is not signed yet, so SmartScreen may say "Windows protected your PC": press
**More info → Run anyway**. Log: `%LOCALAPPDATA%\Tidal Studio\logs\studio.log`.

### Linux (Ubuntu 22.04+, Debian 12+): the .deb package

Download `tidal-studio_…_amd64.deb` from the [latest release](https://github.com/vsalesa/tidal-studio/releases/latest)
and install it with `sudo apt install ./tidal-studio_*_amd64.deb` (apt also installs SuperCollider from your
distribution). Open **Tidal Studio** from your applications menu: it opens in its own GTK window, and closing it stops
everything. With PipeWire, install `pipewire-jack` so SuperCollider can play sound. Log:
`~/.local/share/tidal-studio/logs/studio.log`.

### From the source folder (Windows, Linux, or Mac)

Download or clone this folder and:

| System | What to do |
|---|---|
| **Windows 10/11** | Double-click `install.bat` |
| **macOS** | Open Terminal in the folder and run `./install.sh` |
| **Linux** (Debian/Ubuntu, Fedora, Arch, openSUSE) | `./install.sh` |

The installer speaks English or Spanish depending on your system language (force it with `./install.sh --lang en` or
`install.ps1 -Lang es`). It adds, if missing: Python 3, Git, SuperCollider, SuperDirt (sounds), Haskell (via ghcup) and TidalCycles.
It takes 15–40 minutes the first time (~1 GB download). You can run it again safely: it skips what's already there.

## Usage

| System | Open the studio |
|---|---|
| Windows | Double-click `start.bat` |
| macOS / Linux | `./start.sh` |

Your browser opens at <http://localhost:8765>. Then:

1. Press **New project** and choose blank, wizard or brainstorm.
2. Optionally open **Settings** (gear icon) and connect your AI; without it, the button guide still works.
3. Talk to **Maestro** on the right, try its ideas, or add components from the left.
4. See and edit the code in the **Code** tab (`Ctrl+Enter` applies it).
5. **Hush** stops everything instantly.

### Setting up the AI

| Service | Base URL | Example model |
|---|---|---|
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` |
| OpenRouter | `https://openrouter.ai/api/v1` | `openai/gpt-4o-mini` |
| Groq | `https://api.groq.com/openai/v1` | `llama-3.3-70b-versatile` |
| Ollama (local, free) | `http://localhost:11434/v1` | `llama3.1` |
| LM Studio (local, free) | `http://localhost:1234/v1` | whichever you have loaded |
| Claude (Anthropic API key) | — | `claude-opus-5-5` |
| **Claude with your subscription** (Claude Code, Pro/Max) | — | your plan's default |

**No API key? Use your Claude subscription:** install [Claude Code](https://claude.com/claude-code), run `claude` once in a
terminal and sign in with your Pro or Max plan, then choose «Claude with your subscription» in Settings. Maestro talks to
Claude through the `claude` command on your computer. It counts towards your plan's usage limits and answers a bit
slower than the API (about 10–20 s).

Keys are stored only in `config.json`, on your computer (it is not committed to git). You can also use the
`OPENAI_API_KEY` or `ANTHROPIC_API_KEY` environment variables.

#### Short answers: the result first

Maestro now answers **short by default**: it thinks less, gets to the point and tells you what it did in one or two
sentences, with at most three code fragments explained, one idea and short option cards. The changes to the music, the
options to compare, the plans and the step-by-step flow are the same. With «Claude with your subscription» the `claude`
command also runs with **thinking effort: low** (Settings → *Thinking effort*; it is skipped if your Claude Code is too
old to have `--effort`).

Measured with Sonnet 4.6 on five typical requests (a funky bass, «make it darker», a full house track, «what does jux
rev do?», one plan step): **about 83% fewer output tokens** (18,500 → 3,100), almost all of it hidden reasoning
(14,600 → 180), and **about 3.5× faster** (308 s → 85 s in total). If you want longer explanations while you learn,
choose **Detailed** in Sound Lab → Learning → *How long are its answers?*.

![The answer-length setting in Sound Lab → Learning](docs/screenshots/short-answers.png)

If it doesn't connect, open **Settings → Diagnostics** ([what it checks](#connect-your-ai-with-automatic-detection-and-diagnostics)).

### Skills

Maestro can load **skills** (folders with a `SKILL.md`, the same format as Claude's Agent Skills). Three open-license
music skills come included (Tidal live coding, Strudel recipes and general music composition); open the skills button in the top bar to turn them on or off, mark one «Always load», read it,
or install another one by pasting its GitHub link. Under each of Maestro's answers you see which skills were loaded for
that message and which it actually used. Details and sources: [skills/README.md](skills/README.md).


### Plugins

The same box also installs **Claude Code plugins** (a repo with `.claude-plugin/plugin.json`) and **marketplaces**
(`.claude-plugin/marketplace.json`, which lists several plugins: you pick which ones). Paste the repository link, for
example `https://github.com/jtydhr88/music-composition-skills`. Tidal Studio downloads it with `git` (or GitHub's
`.tar.gz` if you don't have git), copies **only text files** into `my-plugins/<plugin>/` on your computer (never into
this repository) and then:

- its **skills** are used by Maestro like any other (they appear grouped under the plugin in the panel);
- its **commands** (`commands/*.md`) can be typed in Maestro's chat: `/name` or `/plugin:name`, with arguments;
- agents, hooks, MCP and LSP servers are for Claude Code: they are listed but not used.

Each plugin can be turned off (its skills and commands disappear) or removed. Check its license and any `NOTICE` before
sharing its content.

**Included by default: music composition.** The first time Tidal Studio starts with internet, it downloads
[vsalesa/music-composition-skills](https://github.com/vsalesa/music-composition-skills) (the English translation of
jtydhr88's 30-skill composition plugin, MIT) into `my-plugins/`. It is marked **Always use**: Maestro loads its main
`music-composition` skill with every message and always gives one slot to its best-matching skill (harmony, jazz,
groove, form…). It is downloaded instead of shipped in the installer because its reference files quote copyrighted
books (see its `NOTICE`). If you remove it, it doesn't come back; untick «Always use» to make it an ordinary plugin.

**Tidal Studio route.** From v1.2.0 the plugin brings `mc-tidal-studio`, a skills route written for this app
(compose first, choose the sound second, plus Maestro's JSON, `variantes`, `descargar` and the real synths and samples).
When an «Always use» plugin has it, Maestro loads `mc-tidal-studio` with every message **instead of** the plugin's
generic `music-composition` index, and the guaranteed slot still goes to the genre or craft skill that best fits your
request (for example `mc-style-latin-bachata` for «a modern bachata with R&B»). The plugin card says
**Tidal Studio route: mc-tidal-studio** and the skill shows first with a **Tidal Studio route** tag. With an older copy
of the plugin nothing changes: the main skill keeps loading until the plugin updates.

![The Tidal Studio route in the Skills panel](docs/screenshots/skill-route.png)

**Plugins stay up to date.** Every time Tidal Studio starts it asks GitHub whether each plugin you installed from a link
has changed (the last commit that touched the plugin's folder, so a fix counts even if `version` in `plugin.json` wasn't
bumped) and, with **Update plugins automatically at startup** on (the default), downloads the new version and tells you
with a message. Your «On» and «Always use» choices are kept. Untick it to decide yourself: the plugin then shows
**A new version is on GitHub** with an **Update** button, and **Check for updates** looks again without restarting.
Without internet nothing changes and it tries again next time. So when you push a change to
`vsalesa/music-composition-skills`, every Tidal Studio picks it up on its next start. Files you edit by hand inside
`my-plugins/<plugin>/` are replaced by an update.

| A new version on GitHub: one click on Update | Updated (or automatically at startup) |
|---|---|
| ![Plugin update available](docs/screenshots/plugin-update.png) | ![Plugin updated](docs/screenshots/plugin-updated.png) |

### Samples

Your sounds live in `samples/<name>/` (each folder is a Tidal sound: `s "name"`, `s "name:1"` for the second file).
SuperDirt loads them on start and reloads them when you add or delete something. For Freesound, get a free API key at
[freesound.org/apiv2/apply](https://freesound.org/apiv2/apply) and paste it in the library (Search online tab). Tidal
Studio downloads Freesound's high-quality OGG preview, which SuperCollider reads directly.

Maestro can also download sounds by itself while you chat ([see above](#maestro-downloads-the-sounds-it-needs)). Small ones
download straight away; packs over 16 files or about 8 MB wait for your OK. Turn it off with **Web samples** above the chat.

Long loops ([see above](#long-loops-a-library-that-knows-what-to-do-with-them)) are analysed when they arrive and their
tempo, bars, key, type and hits are saved in `samples/library.json`. Analysis uses only Python's standard library for WAV
and AIFF; MP3, OGG, FLAC and M4A use `ffmpeg` if it is installed, otherwise the browser decodes them.

Optional drum machines: `git clone https://github.com/geikha/tidal-drum-machines samples/packs/tidal-drum-machines`
(loaded automatically on the next start).

### GitHub

Open ⚙ Settings → GitHub. Create a **fine-grained token** on GitHub (Settings → Developer settings → Personal access
tokens) with access to your songs repository and the permission **Contents: Read and write**. Type the repository as
`user/name` (or paste its GitHub URL, `https://github.com/user/name` or `…/name.git`; both work). If it doesn't exist yet, «Create private repository» makes it (that needs a token with permission to create
repositories). Then use the cloud button in the top bar to save a version with a message. The token is stored only in
`config.json`.

A repository you just created on GitHub with no files at all (no README) works too: on the first save Tidal Studio makes
an initial commit with a small `README.md` and then saves your song on top of it. Before, that gave the error
«GitHub 409: the repository is empty».

## How it works

[![How Tidal Studio works](docs/diagrams/architecture.png)](docs/diagrams/architecture.svg)

Diagram source: [docs/diagrams/architecture.puml](docs/diagrams/architecture.puml) (PlantUML), rendered to [SVG](docs/diagrams/architecture.svg) and PNG with `docs/diagrams/render.sh`.

- `server/app.py`: local server (Python standard library only, no `pip install`). Listens only on `127.0.0.1`.
- `server/engine.py`: finds and starts `sclang` (with `supercollider/start_superdirt.scd`) and `ghci` (with `tidal/BootTidal.hs`).
  If something is missing it runs in **simulation mode**: the interface works but there is no sound.
- `server/assistant.py`: Maestro's instructions and parsing of its replies (JSON with message, options and track changes).
- `web/catalog.js`: the component catalog. Adding one means adding an object to the list.
- `web/builder.js`: the base-project wizard. `web/wizard.js`: brainstorm questions and offline plan.
- `web/explain.js`: offline code explainer. `web/suggest.js`: offline producer ideas and progress concepts.
- `web/flavors.js`: style recipes (jazz, Latin, techno, lo-fi, ambient).
- `web/doctor.js`: offline code checks and fixes for the Help panel (`/api/fix` with AI). `web/palette.js`: code palette blocks.
- `web/controls.js`: controls in the chat (agentic UI). `web/blocks.js` + `web/edit.js`: blocks view and its editing. `web/card.js`: configurator card. `web/mixer.js`: mix tab. `web/history.js`: undo and history. `web/samples.js` + `server/samples.py`: sample library and Freesound. `server/github.py`: GitHub versions.
- `server/plugins.py`: Claude Code plugins and marketplaces (`my-plugins/`): download, manifests, skills and `/commands`.
- `server/skills.py` + `web/skills.js`: Maestro's skills (`skills/` included, `my-skills/` yours): choosing which to load, install from GitHub, the panel and the chips in the chat.
- `web/timeline.js` + `server/timeline.py` + `tidal/Timeline.ghci`: the Timeline tab. The server asks Tidal (`queryArc`) in its own GHCi; `web/tpat.js` is the approximate in-browser calculator used without the engine.
- `server/instcatalog.py` + `server/instlib.py` + `web/instlib.js`: the instrument library (catalog, downloads, SoundFont/SFZ import, pre-listen). `supercollider/studio-instruments.scd` plays multisampled instruments with notes; `studio-synthlib.scd` holds the built-in synths; `server/engines.py` + `studio-engines.scd` install and load Mi-UGens and VSTPlugin (Surge XT, Vital); `server/photos.py` finds photos on Wikimedia Commons.
- `server/midilive.py` + `supercollider/studio-midi.scd` + `web/midikeys.js`: MIDI keyboard in and out (`s "midi"`, clock, plug/unplug watch). `server/engine.py` audio state + `web/audiostatus.js`: Reconnect audio (`/api/audio`, `/api/audio/restart`). `server/library.py` + `web/library.js`: one library for every sound (`/api/library`, `/search`, `/similar`). `web/replace.js`: replace a sound by selecting its name.
- `server/files.py` + `web/tidalfile.js`: open and save `.tidal` / `.hs` files (File menu). `server/songimport.py` + `server/audioimport.py` + `web/importsong.js`: import a song (MIDI or audio). `server/midigen.py`: generate from your MIDI in a style (`POST /api/import/generate`); `tools/make_example_midi.py` writes the test song `examples/little-tune.mid`.
- `server/fetcher.py` + `web/fetchcard.js`: Maestro finds and downloads missing sounds. `web/variants.js`: Maestro's audible options (live A/B).
- `server/router.py` + `server/songindex.py` + `web/monitor.js`: Maestro's layers, router limits, server-side lock validation and the RAG monitor; the read-only SQLite song index (FTS5), votes and JSONL export (`maestro-data/`). `web/locks.js`: locks per track and part. `web/listen.js`: Listening (baseline, dataset); blind A/B lives in `web/variants.js`.
- `server/loops.py` + `web/loops.js`: long-loops library (analysis of tempo, bars, key and hits, and the code that fits your song).
- `server/ccdetect.py` + `server/llmdiag.py`: Claude Code detection and the Diagnostics panel. `web/courses.js`: genre courses. `web/instruments.js`: instruments. `web/tour.js`: tutorial.
- `web/i18n.js`: language switch. `web/icons.js`: custom SVG icons. `web/style.css`: light «Partitura» theme.

Each track is a Tidal `dN` (d1…d12) with its own effects channel (orbit).

## Troubleshooting

- **No sound**: check the **Log** tab. Run `python3 server/app.py --check` to see what's missing.
- **Linux without sound**: SuperCollider uses JACK. With PipeWire it starts with `pw-jack`; with classic JACK, start it first.
- **macOS asks for microphone permission** for SuperCollider: accept it (it needs it to open audio).
- **Windows: "Haskell se está terminando de instalar en otra ventana"** (Haskell is finishing installing in another window): wait until it finishes and run `install.bat` again.
- **Maestro doesn't answer with Claude**: open **Settings → Diagnostics**. It tells you which step fails (command not found,
  not signed in, model not accepted…) and how to fix it; **Test models** shows which models work.
- **Port in use**: `./start.sh --port 9000`.

## Server options

```
python3 server/app.py [--port 8765] [--no-browser] [--no-engine] [--check]
```

## License

Tidal Studio is free software under the **[GNU Affero General Public License v3.0](LICENSE)** (AGPL-3.0-only): you can
use, study, change and share it, and if you run a modified version as a network service you must offer its source to the
people who use it. The installers also ship other people's work under their own licenses (SuperCollider, SuperDirt and
TidalCycles are GPL-3.0, GHC is BSD-3-Clause, Python is PSF), and the sound packs and skills keep theirs: see
[CREDITS.md](CREDITS.md). To report a vulnerability, see [SECURITY.md](SECURITY.md).
