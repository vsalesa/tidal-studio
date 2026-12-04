# Credits

## Real drummer examples in the genre courses

The courses' «real drummer» examples are performances from the
[Groove MIDI Dataset](https://magenta.tensorflow.org/datasets/groove) by Jon Gillick, Adam Roberts, Jesse Engel,
Mark Wilson and Peter Bilski (Google Magenta, 2019), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The MIDI is not bundled: the studio downloads the dataset's MIDI pack the first time you listen, converts a few bars to
Tidal patterns (quantized, with velocity as `gain` and timing as `nudge`) and may play them with other sounds. The app
shows this credit under every example.

| Course | Performance (file in the dataset) |
|---|---|
| Merengue | `drummer5/session1/9_latin-dominican-merengue_130_beat_4-4.mid` |
| Salsa | `drummer5/session1/14_latin-brazilian-songo_112_beat_4-4.mid` |
| Reggaeton | `drummer1/session1/79_latin-reggaeton_90_beat_4-4.mid` |
| Bossa nova | `drummer5/session1/1_latin-brazilian-bossa_127_beat_4-4.mid` |
| Jazz | `drummer10/session1/1_jazz-swing_124_beat_4-4.mid` |
| Funk | `drummer7/session1/12_funk_102_beat_4-4.mid` |
| House | `drummer1/session3/6_dance-disco_120_beat_4-4.mid` |
| Drum & bass | `drummer1/session1/80_dance-breakbeat_170_beat_4-4.mid` |
| Lo-fi hip hop | `drummer8/session2/10_hiphop_86_beat_4-4.mid` |

## Style profiles learned from songs

`server/data/style_profiles.json` holds statistics measured with `tools/learn_style.py`: rhythm grids, bass chord degrees,
percussion patterns and chord progression counts. It contains no notes or melodies from any song. They were measured from
MIDI files in the [Lakh MIDI Dataset](https://colinraffel.com/projects/lmd/) (Colin Raffel, CC BY 4.0) and
[PDMX](https://zenodo.org/records/15571083) (Long, Novack, Berg-Kirkpatrick and McAuley, CC BY 4.0), plus the
reggaeton drummer of the Groove MIDI Dataset.

## Instrument photos

The instrument photos in `web/img/instruments/` come from [Wikimedia Commons](https://commons.wikimedia.org/).
They were resized and cropped (the guitar and bass were rotated, and the photographer's caption was cropped from the kalimba photo) for the app. Each photo keeps its original license,
and the app shows the author and license under every photo.

| Instrument | Photo | Author | License |
|---|---|---|---|
| Drum kit | [Pearl Midtown compact drum kit](https://commons.wikimedia.org/wiki/File:Pearl_Midtown_compact_drum_kit.jpg) | Englishteacher68 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Piano | [Steinway & Sons concert grand piano, model D-274 (cropped)](https://commons.wikimedia.org/wiki/File:Steinway_%26_Sons_concert_grand_piano,_model_D-274,_manufactured_at_Steinway%27s_factory_in_Hamburg,_Germany_cropped.jpg) | Steinway & Sons; derivative work: Morn | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| Bass guitar | [Fender Jazz Bass 1966](https://commons.wikimedia.org/wiki/File:Fender_Jazz-Bass_1966.jpg) | Th. Ott | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| Guitar | [Yamaha C30M classical guitar](https://commons.wikimedia.org/wiki/File:Gitara_klasyczna_C30M_firmy_Yamaha.jpg) | muzyczny.pl | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Saxophone | [Yamaha Saxophone YAS-62](https://commons.wikimedia.org/wiki/File:Yamaha_Saxophone_YAS-62.tif) | Yamaha Corporation | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Trumpet | [Yamaha Trumpet YTR-8335LA (crop)](https://commons.wikimedia.org/wiki/File:Yamaha_Trumpet_YTR-8335LA_crop.jpg) | Yamaha Corporation | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Marimba | [Bass Marimba](https://commons.wikimedia.org/wiki/File:Bass_Marimba.jpg) | HorsePunchKid | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| Kalimba | [Kalimba](https://commons.wikimedia.org/wiki/File:Kalimba.jpg) | Ernst-Andreas Müller (uploaded by Poipoi, German Wikipedia) | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |

### Instrument library photos

Used as the default photos of the instrument library's categories and instruments (resized to at most 720 px).

| Photo key | Photo | Author | License |
|---|---|---|---|
| `accordion` | [Paris - Accordion Player - 0956](https://commons.wikimedia.org/wiki/File:Paris_-_Accordion_Player_-_0956.jpg) | Jorge Royan | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| `analog_synth` | [DSI Prophet '08, DSI Poly Evolver, Doepfer A-100 Analog Modular System, Elektron Music Machines Octatrack, Moog Minimoog Voyager, and ModularGrid.net Poster angled view](https://commons.wikimedia.org/wiki/File:DSI_Prophet_'08,_DSI_Poly_Evolver,_Doepfer_A-100_Analog_Modular_System,_Elektron_Music_Machines_Octatrack,_Moog_Minimoog_Voyager,_and_ModularGrid.net_Poster_angled_view.jpg) | Knut | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) |
| `bagpipes` | [Great Highlands Bagpipe 001](https://commons.wikimedia.org/wiki/File:Great_Highlands_Bagpipe_001.jpg) | User:Mushummel | Public domain |
| `banjo` | [A Mandolin-banjo](https://commons.wikimedia.org/wiki/File:A_Mandolin-banjo.jpg) | Sally V | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `bassoon` | [Bassoon 001](https://commons.wikimedia.org/wiki/File:Bassoon_001.jpg) | mark.drummer | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) |
| `celesta` | [Celesta Schiedmayer Studio](https://commons.wikimedia.org/wiki/File:Celesta_Schiedmayer_Studio.jpg) | Schiedmayer Celesta GmbH | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `cello` | [Cello study](https://commons.wikimedia.org/wiki/File:Cello_study.jpg) | MichaelMaggs | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| `choir` | [Choir Singing in Worship](https://commons.wikimedia.org/wiki/File:Choir_Singing_in_Worship.jpg) | Johnnybam | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `clarinet` | [Yamaha Clarinet YCL-457II-22](https://commons.wikimedia.org/wiki/File:Yamaha_Clarinet_YCL-457II-22.tiff) | Yamaha Corporation | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `dan_tranh` | [Dantranh top02](https://commons.wikimedia.org/wiki/File:Dantranh_top02.jpg) | Macula Lutea | Public domain |
| `didgeridoo` | [Didgeridoo street player-2](https://commons.wikimedia.org/wiki/File:Didgeridoo_street_player-2.jpg) | Noel Feans; derivative work: Tomer T | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) |
| `double_bass` | [Contrabbasso fatta da Niccolò Amati a Cremona nel 1670](https://commons.wikimedia.org/wiki/File:Contrabbasso_fatta_da_Niccol%C3%B2_Amati_a_Cremona_nel_1670.jpg) | Didier Descouens | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `dulcimer` | [Hammered dulcimer](https://commons.wikimedia.org/wiki/File:Hammered_dulcimer.JPG) | unknown (public domain) | Public domain |
| `flute` | [Flute with musicial notes](https://commons.wikimedia.org/wiki/File:Flute_with_musicial_notes.jpg) | Petar Milošević | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `french_horn` | [French horn front](https://commons.wikimedia.org/wiki/File:French_horn_front.png) | BenP | [CC BY 2.5](https://creativecommons.org/licenses/by/2.5/) |
| `glockenspiel` | [Glockenspiel-malletech](https://commons.wikimedia.org/wiki/File:Glockenspiel-malletech.jpg) | flamurai | Public domain |
| `hammond` | [Hammond B3 (2014-04-14 by jmorland at pixabay)](https://commons.wikimedia.org/wiki/File:Hammond_B3_(2014-04-14_by_jmorland_at_pixabay).jpg) | jmorland | [CC0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `harmonica` | [Hohner Band Harmonica.](https://commons.wikimedia.org/wiki/File:Hohner_Band_Harmonica..jpg) | zoë biggs | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) |
| `harp` | [Salvi harp Diana](https://commons.wikimedia.org/wiki/File:Salvi_harp_Diana.jpg) | N.S.M. s.p.a. | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `harpsichord` | [Clavecin flamand](https://commons.wikimedia.org/wiki/File:Clavecin_flamand.png) | Ratigan (instrument et photo) | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| `koto` | [Koto by Fumie Hihara 2016](https://commons.wikimedia.org/wiki/File:Koto_by_Fumie_Hihara_2016.png) | Jean-Pierre Dalbéra | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) |
| `music_box` | [Singing bird box by Frères Rochat, circa 1810](https://commons.wikimedia.org/wiki/File:Singing_bird_box_by_Fr%C3%A8res_Rochat,_circa_1810.jpg) | Antiquorum | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| `oboe` | [Oboe modern](https://commons.wikimedia.org/wiki/File:Oboe_modern.jpg) | Hustvedt; edited by Gisbert | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| `ocarina` | [2016-01 Ocarina front](https://commons.wikimedia.org/wiki/File:2016-01_Ocarina_front.jpg) | 0x010C | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `pan_flute` | [Flute de pan MHNT ETH AC NH 31 Savès](https://commons.wikimedia.org/wiki/File:Flute_de_pan_MHNT_ETH_AC_NH_31_Sav%C3%A8s.jpg) | Didier Descouens | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `pipe_organ` | [Pipe organ in Wolvendaal Church (Colombo)](https://commons.wikimedia.org/wiki/File:Pipe_organ_in_Wolvendaal_Church_(Colombo).jpg) | Pierre André Leclercq | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `recorder` | [VariousRecorderFlutes](https://commons.wikimedia.org/wiki/File:VariousRecorderFlutes.jpg) | Mussklprozz | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| `rhodes` | [Fender Rhodes](https://commons.wikimedia.org/wiki/File:Fender_Rhodes.jpg) | CasinoKat | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| `shamisen` | [Fukucho playing shamisen](https://commons.wikimedia.org/wiki/File:Fukucho_playing_shamisen.jpg) | WONGPOOVARAK Sethaphong | [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/) |
| `sitar` | [Sitar a string instrument](https://commons.wikimedia.org/wiki/File:Sitar_a_string_instrument.jpg) | Venkatarangan Thirumalai | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `steel_drum` | [Steelpan Instruments at Trinidad and Tobago Carnival](https://commons.wikimedia.org/wiki/File:Steelpan_Instruments_at_Trinidad_and_Tobago_Carnival.jpg) | Kip1234 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `steel_guitar` | [00 Walden Acoustic Guitar D310e body](https://commons.wikimedia.org/wiki/File:00_Walden_Acoustic_Guitar_D310e_body.jpg) | Elmschrat | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `synthesizer` | [Minimoog @ Moogseum, NAMM 2010](https://commons.wikimedia.org/wiki/File:Minimoog_%40_Moogseum,_NAMM_2010.jpg) | Vincent Liu from Orange County, USA | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) |
| `tabla` | [Instrument perkusyjny TABLA firmy Meinl](https://commons.wikimedia.org/wiki/File:Instrument_perkusyjny_TABLA_firmy_Meinl.jpg) | muzyczny.pl | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `taiko` | [Miya Daiko drum - Taiko drums](https://commons.wikimedia.org/wiki/File:Miya_Daiko_drum_-_Taiko_drums.jpg) | Taiko-Kaiser-Drums | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| `timpani` | [Burgwindheim Pauken-20180909-RM-150632](https://commons.wikimedia.org/wiki/File:Burgwindheim_Pauken-20180909-RM-150632.jpg) | Reinhold Möller Ermell | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `trombone` | [Yamaha Tenor trombone YSL-891Z](https://commons.wikimedia.org/wiki/File:Yamaha_Tenor_trombone_YSL-891Z.tif) | Yamaha Corporation | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `tuba` | [Double Wagner tuba by Alexander](https://commons.wikimedia.org/wiki/File:Double_Wagner_tuba_by_Alexander.jpg) | Zanetta | Public domain |
| `tubular_bells` | [Tubular-bells](https://commons.wikimedia.org/wiki/File:Tubular-bells.JPG) | Bjornredtail (English Wikipedia) | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| `upright_piano` | [Steinway & Sons upright piano, model K-132, manufactured at Steinway's factory in Hamburg, Germany](https://commons.wikimedia.org/wiki/File:Steinway_%26_Sons_upright_piano,_model_K-132,_manufactured_at_Steinway's_factory_in_Hamburg,_Germany.png) | Steinway & Sons | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| `vibraphone` | [Vibraphone Resonators](https://commons.wikimedia.org/wiki/File:Vibraphone_Resonators.jpg) | Changku88 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `viola` | [Viola scroll flash](https://commons.wikimedia.org/wiki/File:Viola_scroll_flash.jpg) | Tesla Delacroix | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `violin` | [Violin VL100](https://commons.wikimedia.org/wiki/File:Violin_VL100.png) | Just plain Bill | [CC0](https://creativecommons.org/publicdomain/zero/1.0/) |

Under CC BY-SA, the adapted photos in `web/img/instruments/` are shared under the same license as their originals.
Product and brand names visible on the instruments belong to their owners and do not imply any endorsement.

## Sounds

- [Dirt-Samples](https://github.com/tidalcycles/Dirt-Samples), the default sample set that comes with SuperDirt.
- [VCSL](https://github.com/sgossner/VCSL) (Versilian Community Sample Library), CC0, for marimba and kalimba.
- Sounds you find through the in-app [Freesound](https://freesound.org/) search keep the license shown next to each one.

### Instrument library (downloaded only when you ask)

Tidal Studio does not ship these recordings: it downloads each instrument from its source when you ask for it, and writes
its credit to `samples/CREDITS.md`.

- [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) by Sam Gossner / Versilian Studios, CC0 1.0 (orchestral strings, brass, woodwinds, percussion, keys).
- [VCSL](https://github.com/sgossner/VCSL) (Versilian Community Sample Library), CC0 1.0 (early music, world, percussion, keys, mallets).
- [Salamander Grand Piano](https://archive.org/details/SalamanderGrandPianoV3) by Alexander Holm, CC BY 3.0 (via the [Strudel / dough-samples](https://github.com/felixroos/dough-samples) mirror).
- General MIDI sound sets rendered by [midi-js-soundfonts](https://github.com/gleitz/midi-js-soundfonts) (Benjamin Gleitzman):
  FluidR3 GM by Frank Wen (CC BY 3.0), Musyng Kite (CC BY-SA 3.0) and FatBoy (CC BY-SA 3.0).
- Synth engines you install from the app keep their own licenses: [sc3-plugins](https://github.com/supercollider/sc3-plugins) (GPL-3.0),
  [Mi-UGens](https://github.com/v7b1/mi-UGens) (GPL-3.0, Émilie Gillet's Mutable Instruments modules ported by Volker Böhm), [VSTPlugin](https://git.iem.at/pd/vstplugin) (GPL-3.0),
  [Surge XT](https://surge-synthesizer.github.io/) (GPL-3.0) and [Vital](https://vital.audio/) (its own license). They are installed on your computer, not bundled.

## Maestro's skills

- [`skills/livecoding`](skills/livecoding) from [broomva/skills](https://github.com/broomva/skills), MIT License, © Carlos D. Escobar-Valbuena (broomva).
- [`skills/strudel`](skills/strudel) from [ahgraber/skills](https://github.com/ahgraber/skills), CC0 1.0 (public domain dedication).
- [`skills/music-composition`](skills/music-composition) from [SJY051/music-composition](https://github.com/SJY051/music-composition): based on "Music Composition Agent Skill v1.0" by the Music Composition Agent Skill contributors, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Release, benchmark and validation documents were left out; the skill files are unchanged.
- [`skills/music-evaluate`](skills/music-evaluate) and [`skills/music-compose`](skills/music-compose) from [sb-dev/music-production-skills](https://github.com/sb-dev/music-production-skills) (commit `aa3933b`), MIT License, © 2026 Music Production Skills contributors. Text files only, unchanged.
- [`skills/arrangement-advisor`](skills/arrangement-advisor), [`skills/melody-writer`](skills/melody-writer), [`skills/hook-writer`](skills/hook-writer) and [`skills/prosody-checker`](skills/prosody-checker) from [Vocaler-AI/music-skills](https://github.com/Vocaler-AI/music-skills) (commit `4479796`), MIT License, © 2026 Vocaler. Only each `SKILL.md`, unchanged; scripts, evals and assets were left out.
- Every included skill keeps its `LICENSE` and a `SOURCE.json` (URL, commit, files copied) in its folder; `skills/BUNDLE-MANIFEST.json` lists the SHA-256 of every file.
- Skills you install from the app keep the license of their repository (shown in the Skills panel).

## Licenses of bundled and downloaded software

Tidal Studio's own code is AGPL-3.0-only (see [LICENSE](LICENSE)). The offline installers also include:

| Component | License | Compatible with AGPL-3.0 |
|---|---|---|
| SuperCollider, SuperDirt, Vowel | GPL-3.0 | yes (GPL-3.0 allows combining with AGPL-3.0) |
| TidalCycles (Haskell library) | GPL-3.0 | yes |
| GHC | BSD-3-Clause | yes |
| Python (python-build-standalone) | PSF-2.0 | yes |
| Bundled skills (`skills/`) | MIT, CC BY 4.0 or CC0 (each folder has its own `LICENSE`) | yes; keep the attribution |
| Dirt-Samples | one license per sample (CC0, CC BY and others; see the pack's README) | shipped unmodified as separate data, not relicensed |

Test-only dependencies (Hypothesis, MPL-2.0) are not shipped.

## Third-party code

| Component | Use | License |
|---|---|---|
| [DOMPurify](https://github.com/cure53/DOMPurify) 3.5.1 (`web/vendor/purify.es.mjs`, license in `web/vendor/DOMPURIFY-LICENSE`) | Sanitizes the HTML built from AI/server text (`web/safe.js`) | Apache-2.0 OR MPL-2.0 |
