## What's new in 0.31.0 / Novedades

Your data in your own private repository, restorable on another computer.

- **Settings → Private data repository**: memory, Learning Lab (candidates and evidence), executions (off by default) and prompt versions go to your own private GitHub repository. A four-step graphic and per-area bars show what is here and what is there.
- **Private or nothing**: before every upload it asks GitHub whether the repository is private. If it isn't, nothing is uploaded. Settings and tokens are never uploaded.
- **Restore on another computer**: preview first, then apply. It never deletes or overwrites what you already have, and restored candidates stay candidates.

**Español:** **Tus datos en tu propio repositorio privado, restaurables en otro ordenador.** **Ajustes → Repositorio privado de datos**: memoria, Learning Lab (candidatas y pruebas), ejecuciones (apagado por defecto) y versión de los prompts van a tu repositorio privado de GitHub; un gráfico de cuatro pasos y barras por área muestran lo de aquí y lo de allí. **Privado o nada**: antes de cada subida se pregunta a GitHub si es privado; si no lo es, no se sube nada, y los ajustes y tokens nunca se suben. **Restaurar en otro ordenador**: vista previa y luego aplicar; nunca borra ni pisa lo que ya tienes y las candidatas siguen siendo candidatas.

## What's new in 0.30.0 / Novedades

Learning Lab: what Maestro learns waits for your approval.

- **Memory → Learning Lab**: a funnel graphic (things you said or picked → candidates → approved / discarded / merged) and every candidate with its evidence, with one-click Approve / Discard / Edit.
- **No more duplicates**: near-identical memories are merged into the one you already had (adding evidence), and similar ones are suggested for merging; merges can be undone from the Log.
- **Nothing activates without approval**: «Approve what's very clear by itself» is now off by default. You can turn it on again in Memory → Settings.

**Español:** **Learning Lab: lo que Maestro aprende espera tu aprobación.** **Memoria → Learning Lab**: un gráfico de embudo (lo que dijiste o elegiste → candidatas → aprobadas / descartadas / fusionadas) y cada candidata con sus pruebas, con Aprobar / Descartar / Editar con un clic. **Sin duplicados**: las memorias casi idénticas se fusionan en la que ya tenías (sumando pruebas) y las parecidas se sugieren para fusionar; las fusiones se deshacen desde el Registro. **Nada se activa sin aprobación**: «Aprobar solo lo muy claro» está ahora desactivado por defecto; puedes volver a activarlo en Memoria → Ajustes.

## What's new in 0.29.0 / Novedades

Bass, beat and chords built locally; the AI only fills the creative gaps.

- **Ask in plain words**: “make a salsa bass in D minor”, “add a reggaeton beat”, “jazz chords”. 8 genres, Spanish or English. Built on your computer with 0 AI calls, respecting locked tracks, and undoable.
- **Hybrid on demand**: add “more interesting” and the AI fills just two gaps (a passing note and the ending) with a tiny prompt; it can't change anything else, and if it fails the defaults are used.
- **Settings → Capabilities** shows what was built locally vs hybrid; the Monitor shows the new «Capability» step.
- **Screenshots**: every screenshot of the README and website is refreshed on every release now.

**Español:** **Bajo, ritmo y acordes en local; la IA solo rellena los huecos creativos.** Pide «hazme un bajo de salsa en re menor», «pon un ritmo de reggaeton» o «acordes de jazz» (8 géneros, español o inglés): se construye en tu ordenador con 0 llamadas a la IA, respeta las pistas bloqueadas y se puede deshacer. Si añades «más interesante», la IA rellena solo dos huecos con un prompt mínimo; no puede cambiar nada más y, si falla, se usan los valores por defecto. **Ajustes → Capacidades** muestra lo construido en local frente a lo híbrido y el Monitor el nuevo paso «Capacidad». Y todas las capturas del README y de la web se actualizan en cada versión.

## What's new in 0.28.0 / Novedades

Maestro understands you for free: a local gateway.

- **One order, cheapest first**: exact commands (no AI) → optional local model → normal skills + Claude. Nothing leaves your computer for the first two.
- **Local model (opt-in)**: Settings → Local model. It only acts on a single exact command with high confidence whose evidence is literally in your message; otherwise Maestro works as before. A status panel shows its state, speed and call counters, and the Monitor shows the contract it produced.
- **Not bundled yet**: the installer does not include the model; without it the switch shows «Model missing» and nothing changes.

**Español:** **Maestro te entiende gratis: pasarela local.** Orden de lo más barato a lo más caro: órdenes exactas (sin IA) → modelo local opcional → skills + Claude. **Modelo local (opcional)** en Ajustes → Modelo local: solo actúa con una única orden exacta, confianza alta y evidencia literal en tu mensaje; si no, todo sigue igual. Un panel muestra su estado, velocidad y contadores y el Monitor el contrato que produjo. El instalador aún no incluye el modelo: sin él, el interruptor muestra «Falta el modelo» y nada cambia.

## What's new in 0.26.1 / Novedades

Real time in the Timeline, and Export instead of Record.

- **Timeline in real time**: each bar shows the mm:ss where it starts and the selector shows the time range on screen, calculated from the song's BPM.
- **Export replaces Record**: choose how many cycles (1 cycle, full song or any number), see how long one cycle and one full song pass last, and the WAV is generated by itself: the app plays from cycle 0, records exactly that time (+1.5 s tail so reverb isn't cut) and stops. No manual start/stop.
- Fixes: a stale auto-stop timer can't cut a later recording, recording stops if playback fails to start, long exports (up to 4 h), and no more «0:60.0».

**Español:** **Línea de tiempo en tiempo real**: cada compás muestra el mm:ss en que empieza y el selector el tramo de tiempo visible, según los BPM. **Exportar sustituye a Grabar**: eliges cuántos ciclos (1, la canción entera o los que quieras), ves cuánto dura un ciclo y una pasada entera, y el WAV se genera solo: la app toca desde el ciclo 0, graba justo ese tiempo (+1,5 s de cola para no cortar la reverb) y para. Sin empezar/parar a mano.

## 0.25.0

Your data, safe: updates never touch your songs, memory or settings.

- **Your data has its own folder, outside the program**: `~/Library/Application Support/Tidal Studio/data` on Mac, `%LOCALAPPDATA%\Tidal Studio\data` on Windows, `~/.local/share/tidal-studio/data` on Linux. Folders are named by what they hold, the same as on GitHub: `songs/`, `memory/`, `sounds/`, `knowledge/`, `backups/`, plus `config.json`, `samples/`, `recordings/`, `my-skills/` and `my-plugins/`. The first time 0.25 starts it moves what lived inside the program copy, without overwriting anything (what it doesn't recognise goes to `maestro-data-old/`).
- **A backup before every update** (the updater makes it before running the installer) and **the first time a new version starts**, before any database is opened. Databases are copied with SQLite's backup API, so the copy is consistent even while the app is open, and every file is checked with SHA-256. The last 5 are kept. Large files that rebuild themselves (sample library, knowledge index, local model) are not copied.
- **Restore** in **Settings → Storage → Your data, safe**: it applies the next time you open the app, and first saves your current state in another backup, so a restore can be undone too. A damaged backup is never restored. **Back up now** makes one whenever you want.
- **Your songs also as files**, in `data/songs/<name>/` with the same files as on GitHub (`song.tidal`, `song.json`, `song.musicxml`, `README.md`). You keep editing in the studio as always; if the window loses «My projects» (another port, a new profile, a reinstall), the studio brings them back from these files on its own, and **Bring back any missing** does it by hand.
- **Tested like a real update**: a new automatic test installs version N with its data inside the program, installs N+1 with the real launcher, starts it and checks byte by byte that every file is still there, and then does it again with N+2.

**Español:** **Tus datos tienen su propia carpeta, fuera del programa**: `~/Library/Application Support/Tidal Studio/data` en Mac, `%LOCALAPPDATA%\Tidal Studio\data` en Windows y `~/.local/share/tidal-studio/data` en Linux, con carpetas que se llaman por lo que guardan, igual que en GitHub (`songs/`, `memory/`, `sounds/`, `knowledge/`, `backups/`, además de `config.json`, `samples/`, `recordings/`, `my-skills/` y `my-plugins/`). La primera vez que arranca la 0.25 mueve lo que vivía dentro de la copia del programa sin pisar nada (lo que no reconoce va a `maestro-data-old/`). **Una copia antes de cada actualización** y **la primera vez que arranca una versión nueva**, antes de abrir ninguna base de datos; las bases se copian con la API de copia de SQLite (coherentes aunque la app esté abierta) y cada archivo se comprueba con SHA-256; se guardan las 5 últimas. **Restaurar** en **Ajustes → Almacenamiento → Tus datos a salvo**: se aplica al volver a abrir la app y antes guarda tu estado actual en otra copia, así que también se puede deshacer; una copia dañada nunca se restaura. **Tus canciones también en archivo**, en `data/songs/<nombre>/` con los mismos archivos que en GitHub; si la ventana pierde «Mis proyectos», el estudio las recupera solo. **Probado como una actualización de verdad**: una prueba automática instala la versión N, luego la N+1 con el lanzador real y comprueba byte a byte que no falta nada.

## 0.24.0

Maestro answers short, result first.

- **Less thinking, less text**: by default Maestro gets to the point. One or two sentences on what it did, at most three code fragments explained, one idea, short option cards and plan steps. The music changes, options to compare, plans and step-by-step flow are the same.
- **Claude with your subscription** now runs `claude` with **thinking effort: low** (new *Thinking effort* setting; skipped if your Claude Code has no `--effort`).
- **Measured** with Sonnet 4.6 on five typical requests: about **83% fewer output tokens** (18,500 → 3,100; hidden reasoning 14,600 → 180) and about **3.5× faster** (308 s → 85 s).
- Want longer explanations while you learn? **Sound Lab → Learning → How long are its answers? → Detailed**.

**Español:** **Menos pensar, menos texto**: por defecto Maestro va al grano: una o dos frases con lo que ha hecho, como mucho tres trozos de código explicados, una idea y tarjetas y pasos de plan cortos; los cambios, opciones, planes y el paso a paso son los mismos. **Claude con tu suscripción** lanza `claude` con **esfuerzo al pensar: bajo** (nuevo ajuste; se omite si tu Claude Code no tiene `--effort`). **Medido** con Sonnet 4.6 en cinco peticiones típicas: unos **83% menos tokens de salida** y unas **3,5 veces más rápido**. ¿Quieres explicaciones más largas? **Laboratorio de sonido → Aprender → ¿Cómo de largas son sus respuestas? → Detalladas**.

## 0.23.0

Maestro saves its options as styles for real.

- **The bug**: asked to save some of its options as styles, Maestro answered «saved» but had no way to save anything, so nothing appeared in Memory → My styles.
- **Ask in the chat**: «save the other three as styles», «save A and C as styles», «save all of them», «save this song as a style». When it's clear which ones, the studio saves them right away without AI; if not, Maestro asks or tells the app which ones and the app saves them.
- **Honest confirmation**: the line under the reply is written by the app with what was really saved (names and where to find them). If Maestro says «saved» and nothing was, the app says so.
- **Save as a style** on every option card, also the ones you didn't pick; saved cards show **In My styles**. **Open My styles** opens the right tab.
- If your old options are still in the chat, just ask again: they are saved now.

**Español:** **El fallo**: al pedirle guardar opciones como estilos, Maestro decía «guardado» pero no tenía forma de guardar nada, así que no aparecían en Memoria → Mis estilos. **Pídelo en el chat**: «guárdame las otras tres como estilos», «la A y la C», «todas», «esta canción como estilo»; si se entiende cuáles, se guardan al momento y sin IA; si no, Maestro pregunta o le dice a la app cuáles. **Confirmación honesta**: la escribe la app con lo que se guardó de verdad; si Maestro dice «guardado» y no se guardó nada, la app lo avisa. **Guardar como estilo** en cada tarjeta de opción, también las no elegidas; las guardadas dicen **En Mis estilos**. Si tus opciones antiguas siguen en el chat, pídelo otra vez y se guardan.

## 0.22.0

Effects, the same in every view.

- **One effect chip everywhere**: every effect (`# room`, `# delay`, `# lpf`, `# crush`…) has the same chip in **Tracks**, **Blocks** and the **Code** tab (new *Effects per track* strip above the code): a switch to turn it on or off (off keeps its value, as `{- # room 0.4 -}`), and its name and value, which open the editor.
- **The same editor in all three views**: what the effect does, the on/off switch, a slider, the exact value and Remove setting. Before, Tracks could only switch effects and Blocks could only edit them.
- **+ effect** at the end of each row adds a new one, in every view.
- **Light editor**: the popup now uses the app's light *Partitura* look instead of a dark box.
- In the Code tab, if you typed changes you haven't applied, the chips wait until you press Apply.

**Español:** **Una sola ficha por efecto**: cada efecto tiene la misma ficha en **Pistas**, **Bloques** y **Código** (nueva franja *Efectos por pista* encima del código): un interruptor para encenderlo o apagarlo (apagado guarda su valor, como `{- # room 0.4 -}`) y su nombre y valor, que abren el editor. **El mismo editor en las tres vistas**: qué hace, el interruptor, deslizador, valor exacto y Quitar ajuste; antes en Pistas solo se podía encender y apagar y en Bloques solo editar. **+ efecto** añade uno nuevo en cualquier vista. **Editor claro**: el popup usa el aspecto claro *Partitura* en vez de una caja oscura. En Código, si has escrito cambios sin aplicar, las fichas esperan a que pulses Aplicar.

## 0.21.0

Six more included skills, a skills index that stays, and your own changes as memory candidates.

- **Six more skills, text only and MIT**: music-evaluate and music-compose (sb-dev/music-production-skills) and arrangement-advisor, melody-writer, hook-writer and prosody-checker (Vocaler-AI/music-skills; prosody-checker comes off). Pinned commits, licenses, `SOURCE.json` and a manifest with the SHA-256 of every file; a skill whose files don't match is quarantined and never sent. Scripts are never copied or run.
- **A persistent skills index** (SQLite FTS5 in the data folder): only changed files are re-indexed, it survives restarts, deleted or renamed files leave nothing behind, a broken database is rebuilt by itself and **Skills → Rebuild index** does it by hand. The Markdown files stay the source. Without FTS5, Maestro uses the 0.20 search.
- **Sections with the context they need**: a small section travels with its parent and the exceptions and common mistakes it depends on («never cross the clave» with the bass tumbao), within about 2,000 tokens (3,500 for multi-track requests). Spanish music words are translated to the skills' English (`server/data/music_aliases.json`). On a 60-request test set: right section in 59/60 (0.20: 49/60), exceptions in 100% of the cases that need them (0.20: 50%), similar size. Whether it sounds better is for your ears: blind A/B is ready.
- **Provenance in the panel and the monitor**: each skill shows origin, license, commit, indexed sections and quarantine; under each answer, which sections carried context; the RAG monitor lists every section sent, why, and its estimated tokens. **Router limits → How to load skills** now also offers the 0.20 search and whole skills, for comparison.
- **Independent of your global Claude Code**: Maestro uses the plugins the app downloads into `my-plugins/`, and with the Claude subscription the CLI runs isolated from `~/.claude` skills (`--safe-mode --disable-slash-commands` when available; setting `claudecode.skill_isolation`; Diagnostics shows it). You can uninstall the plugin from your Claude and keep it in Maestro.
- **Your changes as memory candidates**: changing a track's sound yourself counts like picking it by ear (3 times → genre memory), and choosing the same kind of Maestro option again and again (sparser, slower, fewer layers…) proposes a memory that always waits in the Inbox.
- On upgrade, included skill files that the new version no longer ships are removed, unless you edited them.

**Español:** **Seis skills más, solo texto y MIT**: music-evaluate y music-compose, y arrangement-advisor, melody-writer, hook-writer y prosody-checker (esta viene apagada), con commit fijo, licencia, `SOURCE.json` y manifiesto con el SHA-256 de cada archivo; si no coinciden, la skill queda en cuarentena y no se manda. **Índice de skills persistente** (SQLite FTS5): solo reindexa lo que cambia, sobrevive a los reinicios, se rehace solo si se rompe y desde **Skills → Reconstruir índice**; los Markdown siguen siendo la fuente. **Secciones con el contexto que necesitan**: cada sección viaja con su padre y sus excepciones («nunca cruces la clave» con el tumbao), en unos 2.000 tokens (3.500 si toca varias pistas), con vocabulario musical español → inglés; en un banco de 60 peticiones, la sección correcta en 59/60 (0.20: 49/60) y las excepciones en el 100 % de los casos que las necesitan (0.20: 50 %); si suena mejor lo decide tu oído en la escucha a ciegas. **Procedencia** en el panel y el monitor RAG (cada sección enviada, por qué y sus tokens). **Independiente de tu Claude Code global**: usa los plugins de `my-plugins/` y la CLI va aislada de `~/.claude`, así que puedes desinstalar el plugin de tu Claude y seguir usándolo en Maestro. **Tus cambios como candidatos a memoria**: cambiar tú el sonido cuenta como elegirlo de oído, y elegir muchas veces el mismo tipo de opción de Maestro propone una memoria que siempre va a la Bandeja.

## 0.20.0

Skills à la carte: only what's needed goes into Maestro's context.

- **Only the sections that fit**: each skill and its reference files are split into sections; for each message Maestro gets the skill's introduction and only the sections that fit what you asked and the course step, chosen by a local search (BM25) on your computer, without AI. With the included skills, about **55% fewer skill characters** per message.
- **A short catalog**: only the skills that may fit are listed; the rest are just counted.
- **The always-loaded route by parts**: `mc-tidal-studio` (or any pinned skill) sends its introduction and the part for this step, plus the index of its other sections.
- **More only if needed**: below each skill goes the index of what wasn't sent. If Maestro really needs a section it asks for it (`mas_skills`) and gets it in a second call, only then; the chat shows which one it asked for.
- **Measured**: the RAG monitor shows the skill characters sent next to what sending them whole would have cost, per request and in total. **Router limits → How to load skills** switches back to whole skills (the 0.19 behaviour); the limits (24,000 / 9,000 characters, 2 skills besides the pinned ones) are unchanged.

**Español:** **Solo las secciones que encajan**: cada skill y sus referencias se trocean por secciones y en cada mensaje Maestro recibe la introducción de la skill y solo las secciones que encajan con lo que pides y con el paso del curso, elegidas con una búsqueda local (BM25) en tu ordenador, sin IA; con las skills incluidas, **un 55 % menos de caracteres de skills** por mensaje. **Catálogo corto**: solo las skills que pueden encajar. **La ruta que se carga siempre, por partes**: `mc-tidal-studio` manda su introducción y la parte de este paso, más el índice del resto. **Más solo si hace falta**: si Maestro necesita una sección que no se mandó, la pide (`mas_skills`) y le llega en una segunda llamada; el chat enseña cuál pidió. **Medido**: el monitor RAG enseña los caracteres enviados frente a mandarlas enteras, y **Límites del enrutador → Cómo cargar las skills** vuelve al modo de antes. Los topes (24.000 / 9.000 caracteres, 2 skills además de las fijadas) no cambian.

## 0.19.0

Memory synced with GitHub: move to another computer, or share it with someone.

- **Both ways**: approved memories, your styles and your cases in `tidal-studio/` of your repository are now synced, not just copied. On a **new computer**, connect the same repository and everything comes back by itself a few seconds after starting; anything you had already added there is merged, never overwritten.
- **Deletions travel both ways**: what you delete (or send back to the inbox) here is deleted on GitHub, and what you deleted on another computer is deleted here. Everything brought from GitHub goes in the Log and can be undone. If both computers changed the same thing, this computer wins.
- **See where each thing is**: every memory, style and case shows **on GitHub**, **change not uploaded** or **only here**. **Compare with GitHub** lists what would be uploaded, brought or deleted, without touching anything.
- **Automatic retries** after 1, 5, 15 and 30 minutes when a sync fails, and the app says when.
- **Someone else's memory**: paste the link to their repository (Memory → Settings). Their memories land in your inbox so you choose, their cases in Cases and their styles in My styles, without the notes of their songs.
- Fixes a 0.18 risk: on a fresh install, the first backup could overwrite the memories already saved on GitHub. Backups made by 0.18 are read and upgraded.

**Español:** **Sincronización en los dos sentidos** de las memorias aprobadas, tus estilos y tus casos (`tidal-studio/` en tu repositorio): en un **ordenador nuevo** conectas el mismo repositorio y todo vuelve solo al arrancar, juntándose con lo que ya tuvieras. **Los borrados viajan en los dos sentidos** y todo lo que llega de GitHub queda en el Registro y se puede deshacer; si los dos ordenadores cambiaron lo mismo, gana este. **Ves dónde está cada cosa** (en GitHub, cambio sin subir, solo aquí) y **Comparar con GitHub** te enseña qué pasaría sin tocar nada. **Reintentos automáticos** si falla. **La memoria de otra persona**: pega el enlace de su repositorio y sus memorias llegan a tu bandeja para que elijas, sus casos a Casos y sus estilos a Mis estilos, sin las notas de sus canciones. Corrige un riesgo de la 0.18: en una instalación nueva, la primera copia podía pisar las memorias que ya estaban en GitHub.

## 0.18.0

Maestro v2, fifth release of five: memory and styles.

- **Maestro remembers you, by scope**: this song, this course, the genre or always. Say it in the chat («remember that in house I prefer claps with a short room», answered without AI) or just pick by ear: picking the same sound 3+ times for the same role and genre becomes a memory of that genre. Before answering, Maestro reads only what applies, the most specific first (brain button).
- **A validation layer**: very clear memories are approved by themselves; doubtful ones (said in passing, contradicting another memory, a tempo far from the genre's) wait in the **Inbox** until you approve them. Auto-approve can be turned off.
- **A log where everything can be undone**: every memory, style or case added, changed or deleted, and who did it.
- **My styles**: save a song's groove, roles, instruments, effects and tempo (not its notes). Use it as **inspiration** (Maestro writes new material), **transformation** (another key, tempo or instruments with the studio's generator, listen first, ask for another version) or **literal copy** (only if you pick it, logged). Also from New project → From one of my styles.
- **Share styles through GitHub** (`styles/` in your repository) and **import them from a link**. Shared styles never carry your notes.
- **Musical cases**: a problem, the code before and after and why you accepted it. «Save as a case» appears when you pick one of Maestro's options; Maestro reads your closest cases when you ask for something similar.
- **Automatic GitHub backup** of approved memories, styles and cases (`tidal-studio/`), never the inbox, votes or audio.
- **Storage panel** (Settings → Storage): what takes space, what happens if you delete it (rebuilds itself, downloads again, turns a feature off, yours) and what SuperDirt loads at start. Nothing is deleted on its own.

**Español:** **Maestro te recuerda, por ámbitos**: esta canción, este curso, el género o siempre. Díselo en el chat («recuerda que en house prefiero palmas con sala corta», se contesta sin IA) o simplemente elige de oído: elegir el mismo sonido 3+ veces para el mismo papel y género se convierte en una memoria de ese género. **Capa de validación**: lo muy claro se aprueba solo; lo dudoso (dicho de pasada, que contradice otra memoria o un tempo lejos del género) espera en la **Bandeja**. **Registro donde todo se deshace**. **Mis estilos**: guarda el groove, los papeles, los instrumentos, los efectos y el tempo de una canción (no sus notas) y úsalo como **inspiración**, **transformación** (otra tonalidad, tempo o instrumentos, escuchando antes) o **copia literal** (solo si la eliges, y queda registrada); compártelo por GitHub e impórtalo desde un enlace. **Casos musicales**: un problema, el antes y el después y por qué lo aceptaste; Maestro los usa como ejemplo. **Copia automática en GitHub** de lo aprobado. **Panel de almacenamiento**: qué ocupa sitio, qué pasa si lo borras y qué carga SuperDirt al arrancar; nada se borra solo.

## 0.17.0

Maestro v2, fourth release of five: genres.

- **Four new courses**: **reggae & dub** (one drop, the bass that leads, skank and bubble organ, melodica, a dub step with echo), **boom bap hip hop** (MPC swing, chords chopped like a sample, an upright bass that follows the kick, a trumpet hook), **afrobeat** (Tony Allen's drums, bell and shekere, a repeating bass, two interlocking guitars, unison horns) and **bachata** (güira, bongo, syncopated bass, second guitar and requinto). Bachata is in **beta**: the library's guitar still needs a listening check, so choose another one by ear if you don't like it.
- **Real drummers** (Groove MIDI Dataset, CC BY 4.0) for reggae, boom bap and afrobeat. The new genres also work with «Another version» and «Generate from your MIDI».
- **Cumbia variants, chosen before the rhythm**: Colombian (coastal), sonidera (Mexico), villera (Argentina) and chicha (Peru), each with its own tempo, tradition, percussion and lead instrument. Maestro is told which one you picked.
- **The course's form goes into the score**: every course has named sections (intro, verse, mambo, dub…). Its melody, chord and bass tracks go into the score in the course's key, the Score dialog shows the form, and the `.musicxml` carries it as rehearsal marks.
- **Choose a sound by ear inside any course**: each track already in your song has «Choose the sound by ear». It compares your sound with the 3 best ones that already play, and your pick is learned for that genre.
- **A warning when a course sound doesn't play yet**: which sounds are downloading (freely licensed), which are loading and which aren't available.

**Español:** **Cuatro cursos nuevos**: **reggae y dub** (one drop, el bajo que manda, skank y órgano burbuja, melódica, un paso de dub con eco), **hip hop boom bap** (swing de MPC, acordes troceados como un sample, contrabajo que sigue al bombo, gancho de trompeta), **afrobeat** (la batería de Tony Allen, campana y shekere, bajo que repite, dos guitarras que se entrelazan, metales al unísono) y **bachata** (güira, bongó, bajo sincopado, segunda guitarra y requinto). La bachata va en **beta**: la guitarra de la biblioteca aún hay que oírla; si no te convence, elige otra de oído. **Bateristas reales** (Groove MIDI Dataset, CC BY 4.0) para reggae, boom bap y afrobeat; los géneros nuevos funcionan con «Otra versión» y «Generar desde tu MIDI». **Variantes de cumbia elegidas antes del ritmo**: colombiana (costeña), sonidera (México), villera (Argentina) y chicha (Perú), cada una con su tempo, tradición, percusión e instrumento solista; Maestro sabe cuál has elegido. **La forma del curso va a la partitura**: cada curso tiene sus secciones (intro, verso, mambo, dub…), sus pistas de melodía, acordes y bajo entran en la partitura en la tonalidad del curso y el `.musicxml` la guarda como marcas de ensayo. **Elige un sonido de oído dentro de cualquier curso**, y tu elección se aprende para ese género. **Aviso de sonidos del curso que aún no suenan**.

## 0.16.0

Maestro v2, third release of five: sounds that learn.

- **Sound Lab** (flask button): measures how each sound sounds (attack, decay, brightness, pitch, noise), only when you ask and all on your computer. Choose the sources: downloaded library instruments, your sounds and downloads, built-in Dirt-Samples, stems of imported songs, and bought packs (their folder; measured for you only, never shared). WAV needs nothing; mp3/ogg/flac/aiff use the audio tools. Measures are kept in `maestro-data/sounds.db`.
- **Four states per sound**: in the catalog, downloaded, loaded in SuperDirt, plays. They show as dots in the library and the replace card; Maestro is told which sounds don't play right now and only suggests ones that do.
- **Compare the best 3 by ear**: select a sound's name in a track and press it on the replace card. Your sound plus the 3 best matches that already play, on the same phrase, each described in words. Your pick teaches the ranking (per role and genre), without AI.
- **Sound recipes**: 14 ready recipes as Tidal code; listen, add as a track, or combine two (layer, blend, in between) and save to My recipes. Maestro knows your recipes and can combine them itself.
- **Optional automatic critic** (off by default): groove, harmony and form scores plus a one-line hint on Maestro's options and on «Another version».
- **Questions**: choose how often Maestro asks you concrete questions (never, sometimes, often).
- **CLaMP 3, experimental**: optional install into the audio tools; it turns on per genre once you have 10+ songs of that genre and gives Maestro your most similar songs as examples. Bought packs never go in. Not yet tested on many machines; everything works without it.

**Español:** **Laboratorio de sonido** (botón del matraz): mide cómo suena cada sonido (ataque, caída, brillo, nota, ruido), solo cuando lo pides y todo en tu ordenador; eliges las fuentes: instrumentos de la librería, tus sonidos y descargas, Dirt-Samples, pistas separadas de canciones importadas y packs comprados (solo para ti, nunca se comparten). **Cuatro estados por sonido**: en el catálogo, descargado, cargado en SuperDirt y suena; Maestro solo propone lo que suena. **Comparar los 3 mejores de oído**: selecciona el nombre de un sonido y compáralo con los 3 que mejor encajan sobre la misma frase; tu elección enseña al orden, sin IA. **Recetas de sonido**: 14 recetas en código Tidal; escúchalas, añádelas o combina dos (capa, mezcla, intermedia) y guárdalas en Mis recetas; Maestro también las combina. **Crítico automático opcional** (apagado por defecto): groove, armonía y forma con una pista de una línea. **Preguntas**: elige cada cuánto Maestro te pregunta. **CLaMP 3, experimental**: instalación opcional que se activa por género desde 10 canciones tuyas; los packs comprados no entran nunca; aún sin probar en muchos ordenadores, y todo funciona sin él.

## 0.15.0

Maestro v2, second release of five: the score.

- **Every song is `.tidal` + `.musicxml`**: a MusicXML score (the standard format MuseScore, Sibelius, Finale and Dorico open) with the song's melody, chords and bass travels with the Tidal code: in the app, next to your file on disk (`song.tidal` + `song.musicxml`), on GitHub and in the song index. Rhythm grooves and effects stay in Tidal.
- **Maestro composes in the score**: when you ask for a melody, chords or a bass it writes the notes in the score first and the app translates them to Tidal, one bar per cycle. In a plan, each step adds its section to the same score.
- **Score button**: each part as a piano roll with its notes as text; **Download .musicxml** to open it in MuseScore and **Import** it back (the tracks are regenerated).
- **Hand edits**: if you edit a track that comes from the score, choose **Send to the score** or **Keep it as free code**. Code with Tidal tricks (`every`, `jux`, `|+`…) stays free code.
- **More musical melodies**: a motif, its displaced answer, a sequence or climax and a cadence that breathes and lands on the tonic, in every 4-bar phrase.
- **Another version** on course steps with a melody, bass or chords track: three new takes over the rest of your song, which stays frozen.
- **Per-track fingerprints**: Maestro's changes apply directly only if the tracks it touched didn't change while it was thinking; otherwise they arrive as an option.

**Español:** **Cada canción es `.tidal` + `.musicxml`**: una partitura MusicXML (el formato estándar de MuseScore, Sibelius, Finale y Dorico) con la melodía, los acordes y el bajo viaja con el código Tidal: en la app, junto a tu archivo en disco, en GitHub y en el índice de canciones; el groove y los efectos se quedan en Tidal. **Maestro compone en la partitura**: cuando le pides melodía, acordes o bajo escribe primero las notas y la app las traduce a Tidal, un compás por ciclo; en un plan, cada paso añade su sección. **Botón Partitura**: cada parte como piano roll, **Descargar .musicxml** para abrirla en MuseScore e **Importar** de vuelta. **Ediciones a mano**: si cambias una pista que sale de la partitura, elige **Llevar a la partitura** o **Dejarla como código libre**. **Melodías más musicales**: motivo, respuesta desplazada, secuencia o clímax y cadencia que respira y acaba en la tónica. **Otra versión** en los pasos de curso: tres versiones nuevas sobre el resto de tu canción, que no cambia. **Huella por pista**: los cambios de Maestro se aplican directamente solo si las pistas que tocó no cambiaron mientras pensaba.

## 0.14.0

Maestro v2, first release of five (plan in `docs/maestro-v2` on the `feature/maestro-v2-blueprint` branch).

- **Locks**: lock a whole track or just its rhythm, notes, sound, effects or mix, and the BPM. Maestro, ideas, options and courses can't change what you locked (the app checks every proposal; the server drops whatever touches a fully locked track or the BPM). You can still edit by hand. If the song changed while Maestro was thinking, its proposal arrives as an option instead of being applied.
- **Blind A/B**: on Maestro's options, press **Blind** to vote by ear with names and code hidden; then Maestro tells you which one it was. Every vote, pick and undone pick is stored on your computer (never audio).
- **Listening** (ear button): baseline rating 1-5 per genre with what is missing, your counts, and **Export JSONL** for a future model of your own.
- **RAG monitor** (monitor button): Maestro's layers as a live diagram (local rules, song index, library, skills, LLM, validation) with time, hits, tokens and cache per layer, the share of requests answered without the LLM, and **Router limits** (max tokens, options at most, context tracks, local-answer confidence, AI timeout, layers on/off).
- **Local answers without AI**: «which of my songs use supersaw?», «my songs», «search my songs for …» are answered from a read-only SQLite copy of your saved songs (full-text search), in `maestro-data/`.

**Español:** **Candados**: bloquea una pista entera o solo su ritmo, notas, sonido, efectos o mezcla, y el BPM; Maestro, las ideas, las opciones y los cursos no pueden cambiar lo bloqueado, y tú sí puedes editarlo a mano. Si la canción cambió mientras Maestro pensaba, su propuesta llega como opción. **A/B a ciegas**: en las opciones de Maestro pulsa **A ciegas** y vota de oído sin nombres ni código; luego te dice cuál era. Cada voto, elección y elección deshecha se guarda en tu ordenador (nunca audio). **Escucha** (botón de la oreja): nota de línea base del 1 al 5 por género con lo que le falta, tus contadores y **Exportar JSONL**. **Monitor RAG** (botón del monitor): las capas de Maestro como diagrama en vivo con tiempo, aciertos, tokens y caché, el porcentaje sin LLM y los **Límites del enrutador**. **Respuestas locales sin IA**: «¿qué canciones mías usan supersaw?», «mis canciones» o «busca en mis canciones …» se responden con una copia SQLite de solo lectura de tus canciones guardadas.

## 0.13.1

- **Songs opened from GitHub show their GitHub path**: the tab and the line above the title show `user/repo/songs/name`, never a path on your computer, even if you also have a `.tidal` file with the same name (that file keeps its own tab). Ctrl+S / ⌘S on a GitHub song saves a new version to GitHub.
- **Upload songs from my computer** (Settings → GitHub): choose a folder, tick the `.tidal` / `.hs` files and upload them all at once, one commit per song, with their extra code. A name already in the repository is uploaded as `name-2`, so nothing is overwritten.
- **Delete the local files after uploading them** (optional): only after GitHub confirmed the upload and the song read back from GitHub is identical, and only if the file didn't change meanwhile. It goes to the Trash / Recycle Bin.
- **Create new songs directly on GitHub** (Settings → GitHub): any template (blank, wizard, brainstorm, course, MIDI, audio…) creates the song in your repository as soon as it has its first track.

**Español:** **Las canciones abiertas desde GitHub enseñan su ruta en GitHub** (`usuario/repo/songs/nombre`), nunca una ruta de tu ordenador, aunque tengas un `.tidal` con el mismo nombre; Ctrl+S / ⌘S guarda una versión nueva en GitHub. **Subir canciones desde mi ordenador** (Ajustes → GitHub): eliges una carpeta, marcas los `.tidal` / `.hs` y los subes todos de una vez, un commit por canción; si el nombre ya existe se sube como `nombre-2`. **Eliminar los archivos locales después de subirlos** (opcional): solo cuando GitHub ha confirmado la subida y la canción leída de vuelta es idéntica, y si el archivo no ha cambiado; va a la Papelera. **Crear las canciones nuevas directamente en GitHub**: cualquier plantilla crea la canción en tu repositorio en cuanto tiene su primera pista.

## 0.13.0

- **Your keyboard both ways**: tracks can now play on your MIDI keyboard (one button per track in «Send to my keyboard»), with the keyboard's own sound (GM program), MIDI clock with start/stop so its arpeggiator follows your song, and All Notes Off when you press Hush. Keep playing the keyboard live on top of your song, and record in time with it.
- **Plug in, unplug: the audio recovers**: keyboards are found when you plug them in and dropped when you unplug them, with their held notes released; the keyboard plays on its own channel so it never touches your tracks; on the Mac the studio no longer opens an audio input (a USB piano used to change the sample rate and silence everything). If the sound stops anyway, a bar offers **Reconnect audio** and lets you pick the output, without stopping your song.
- **One library for every sound**: built-in sounds, the instrument library, your uploads, Freesound, packs, what Maestro downloaded and your loops, all in one list with the same search and the same buttons (listen, download, add). Where a sound comes from is just a small label.
- **Replace a sound by selecting its name**: select a sound name inside `s "…"` and a card suggests similar sounds (the ones you have first, then one-click downloads), with a search box, listen-before-choosing, and change it just there, in the track or in the whole song.

**Español:** **Tu teclado en los dos sentidos**: las pistas ya pueden sonar en tu teclado MIDI (un botón por pista en «Enviar a mi teclado»), con el sonido del propio teclado (programa GM), reloj MIDI con start/stop para que su arpegiador siga tu canción, y All Notes Off al pulsar Silencio. Sigue tocando el teclado en directo encima de tu canción y graba a compás con ella. **Enchufar y desenchufar: el audio se recupera**: los teclados se detectan al enchufarlos y se quitan al desenchufarlos, soltando sus notas; el teclado suena por su propio canal y no toca tus pistas; en el Mac el estudio ya no abre entrada de audio (un piano USB cambiaba la frecuencia de muestreo y lo dejaba todo en silencio). Si aun así se va el sonido, una barra ofrece **Reconectar audio** y elegir la salida, sin parar tu canción. **Una sola librería para todos los sonidos**: los incluidos, la biblioteca de instrumentos, lo que subes, Freesound, packs, lo que bajó Maestro y tus loops, en una sola lista con el mismo buscador y los mismos botones (escuchar, descargar, añadir). De dónde viene cada sonido es solo una etiqueta. **Cambia un sonido seleccionando su nombre**: selecciona el nombre de un sonido dentro de `s "…"` y una tarjeta te propone sonidos parecidos (primero los que ya tienes, luego los que se bajan en un clic), con buscador, escucha antes de elegir, y cámbialo solo ahí, en la pista o en toda la canción.

## 0.12.1

- **Fix: save songs to an empty GitHub repository**: a repository you just created on GitHub with no files (no README) gave «GitHub 409: the repository is empty» when saving. Now the first save adds a small README as the first commit and saves your song on top. The configured branch is created if it doesn't exist, and the repository field also accepts a pasted GitHub URL (`https://github.com/user/repo`, `.git`).

**Español:** **Arreglo: guardar canciones en un repositorio de GitHub vacío**: un repositorio recién creado en GitHub sin ficheros (sin README) daba «GitHub 409: el repositorio está vacío» al guardar. Ahora el primer guardado añade un README pequeño como primer commit y guarda tu canción encima. Si la rama configurada no existe, se crea, y el campo del repositorio también acepta la URL de GitHub pegada (`https://github.com/usuario/repo`, `.git`).

## 0.12.0

- **Play your MIDI keyboard**: plug in your USB piano and press **MIDI keyboard**. It sounds right away with the instrument you pick (SuperCollider listens to it, so it works in the Mac app too), the keys light up on screen, and what you play **turns into Tidal tracks**, one per hand, snapped to a grid, with the key and chords. Record with a count-in and metronome or in time with your song from its next bar; the code is written live while you play; or turn your last phrase into code without having pressed Record. Then add it to your song, ask Maestro to explain it and continue it, generate it in a style, or download the .mid. No keyboard? Use the on-screen keys or your computer keys.

**Español:** **Toca tu teclado MIDI**: enchufa tu piano USB y pulsa **Teclado MIDI**. Suena al momento con el instrumento que elijas (lo escucha SuperCollider, así que funciona también en la app de Mac), las teclas se iluminan en pantalla y lo que tocas **se convierte en pistas de Tidal**, una por mano, cuadradas a una rejilla, con la tonalidad y los acordes. Graba con cuenta atrás y metrónomo o a compás con tu canción desde su siguiente compás; el código se escribe mientras tocas; o convierte tu última frase sin haber pulsado Grabar. Luego añádela a tu canción, pide a Maestro que te la explique y la continúe, genérala en un estilo o descarga el .mid. ¿Sin teclado? Usa las teclas de la pantalla o las del ordenador.

## 0.11.0

- **Tidal Studio updates itself**: at startup and every 12 hours it checks GitHub for a new version and shows a card with what's new. **Update now** downloads the installer for your computer with a progress bar and verifies it (SHA-256); **Install and restart** closes the app, installs the new version (your Mac asks for your password, Windows for permission) and opens it again. Your songs, samples, plugins and settings are left alone.
- **Check by hand or turn it off** in Settings › Updates, and **Skip this version** if you'd rather wait. On the Mac also from **Tidal Studio › Check for Updates…**. This is the last version you install by hand.

**Español:** **Tidal Studio se actualiza solo**: al arrancar y cada 12 horas mira en GitHub si hay versión nueva y te enseña una tarjeta con las novedades. **Actualizar ahora** descarga el instalador de tu ordenador con barra de progreso y lo comprueba (SHA-256); **Instalar y reiniciar** cierra la app, instala la versión nueva (el Mac te pide tu contraseña y Windows, permiso) y la vuelve a abrir. Tus canciones, samples, plugins y ajustes no se tocan. **Búscalas a mano o desactívalo** en Ajustes › Actualizaciones, y **Salta una versión** si prefieres esperar. En el Mac también desde **Tidal Studio › Buscar actualizaciones…**. Es la última versión que instalas a mano.

## 0.10.0

- **Generate from your MIDI, in any style**: upload a MIDI of yours, pick one of 11 styles (merengue, salsa, cumbia, reggaeton, bossa nova, jazz, funk, house, techno, drum & bass, lo-fi) and what to keep (melody, chords, bass, drums, tempo); the studio writes the rest in that style over your chords, offline and without AI: course drums, bass and accompaniment with rhythms measured in real songs, and a new call-and-response melody if you don't keep yours. Each track says where it comes from; try another version, change style, then ask Maestro to turn it into a whole song. Also from the genre courses (Make my MIDI Merengue) and from song import.
- **Maestro makes a plan for big requests and goes step by step**: ask for a whole song or a big change and Maestro first shows a plan of 3 to 6 steps to approve, edit or skip, then does it all in a row or step by step. Each step is applied, explained and saved as soon as it's done, with a progress bar at the top of the chat.
- **No more lost work on timeouts**: if a step takes too long, the finished steps stay in your song and you retry only that step; a normal request that times out can be turned into a plan with one click. The AI is now only cut off when it stops sending anything for 5 minutes (`ai_timeout`), not while it's still answering.
- **Cancel what you sent to the chat**: while Maestro is thinking, Cancel (in its message, the square send button or Esc) stops the AI call at once, applies nothing and puts your message back in the box; cancelling a plan step pauses the plan.
- **Better audio import**: audio import separates instruments with MSST (ZFTurbo's SCNet XL model, downloaded on first use) plus Demucs for the bass; choose Quality (MSST) or Fast (Demucs) per song; existing audio tools are offered an update.
- **Maestro caches what it loads and finds**: prompt caching with Claude (API and subscription) and OpenAI-compatible providers, skills kept in memory, and internet sound searches saved in `cache/`.
- **Hear a real drummer in the genre courses**: nine courses bring a real drummer's performance in MIDI (Groove MIDI Dataset, Google Magenta, CC BY 4.0): Dominican merengue, reggaeton, bossa nova, Cuban songo, swing, funk, disco, breakbeat and hip hop. It downloads once (3 MB) and becomes Tidal tracks that keep the strength and timing of every hit, played with the course's instruments; listen to it or add it to your song. The reggaeton course now accents and pushes like the real drummer.
- **Styles learned from real songs**: 31 Latin songs in MIDI were measured (bass, piano, horns, percussion and chords, as statistics only) and Maestro now gets that profile for merengue, salsa, cumbia, bossa nova and reggaeton. The merengue course's bass, piano and tambora were rewritten from it. Each course can also load your own example MIDI, and `tools/learn_style.py` learns a genre from your MIDI folder.
- **Several songs open at once, in tabs**: each song opens in its own tab (new project, open file, GitHub, My projects, imports and generated songs); switch with a click or Alt+1…9 (⌘⇧[ ] in the Mac app), close with × and it asks only if there are unsaved changes. The File menu opens `.tidal` files from your disk and from GitHub side by side. Only the front tab plays.
- **Maestro sees what you just downloaded**: new samples, instruments, loops and synth engines are read from disk with every message (newest first, marked NEW for 2 hours), so Maestro no longer says a sound you just got isn't there; sounds loaded while SuperDirt was still starting are no longer lost.
- **Faster, more reliable releases**: installers are built once per release, and the Linux/Windows build cache is fixed.

**Español:** **Genera desde tu MIDI, en cualquier estilo**: sube un MIDI tuyo, elige uno de 11 estilos (merengue, salsa, cumbia, reggaeton, bossa nova, jazz, funk, house, techno, drum & bass, lo-fi) y qué te quedas (melodía, acordes, bajo, batería, tempo); el estudio escribe el resto en ese estilo sobre tus acordes, sin conexión y sin IA: batería del curso, bajo y acompañamiento con ritmos medidos en canciones reales, y una melodía nueva de pregunta y respuesta si no te quedas la tuya. Cada pista dice de dónde sale; prueba otra versión, cambia de estilo y luego pide a Maestro que la convierta en una canción entera. También desde los cursos (Hacer mi MIDI Merengue) y al importar una canción. **Maestro hace un plan para las peticiones grandes y va paso a paso**: pide una canción entera o un cambio grande y Maestro primero te enseña un plan de 3 a 6 pasos para aprobarlo, cambiarlo o saltártelo, y luego lo hace todo seguido o paso a paso. Cada paso se aplica, se explica y se guarda en cuanto termina, con una barra de progreso arriba del chat. **Ya no se pierde trabajo por un timeout**: si un paso tarda demasiado, los pasos hechos siguen en tu canción y reintentas solo ese paso; una petición normal que da timeout se convierte en un plan con un clic. La IA ahora solo se corta si pasa 5 minutos sin mandar nada (`ai_timeout`), no mientras sigue respondiendo. **Cancela lo que has enviado al chat**: mientras Maestro piensa, Cancelar (en su mensaje, el botón cuadrado de enviar o Esc) corta la llamada a la IA al momento, no aplica nada y te devuelve el mensaje a la caja; si cancelas un paso de un plan, el plan se pausa. **Escucha a un baterista real en los cursos de géneros**: nueve cursos traen la interpretación de un baterista real en MIDI (Groove MIDI Dataset, Google Magenta, CC BY 4.0): merengue dominicano, reggaeton, bossa nova, songo cubano, swing, funk, disco, breakbeat y hip hop. Se descarga una vez (3 MB) y se convierte en pistas de Tidal que conservan la fuerza y el tiempo de cada golpe, con los instrumentos del curso; escúchalo o añádelo a tu canción. El curso de reggaeton ahora acentúa y empuja como el baterista real. **Estilos aprendidos de canciones reales**: se han medido 31 canciones latinas en MIDI (bajo, piano, metales, percusión y acordes, solo como estadística) y Maestro recibe ese perfil para merengue, salsa, cumbia, bossa nova y reggaeton; el bajo, el piano y la tambora del curso de merengue se han reescrito con él. Cada curso puede cargar además tu propio MIDI de ejemplo, y `tools/learn_style.py` aprende un género de tu carpeta de MIDI. **Mejor importación de audio**: la importación de audio separa los instrumentos con MSST (modelo SCNet XL de ZFTurbo, se descarga la primera vez) y el bajo con Demucs; eliges Calidad (MSST) o Rápido (Demucs) en cada canción; si ya tenías las herramientas de audio, te ofrece actualizarlas. **Maestro guarda en caché lo que carga y encuentra**: caché de prompts con Claude (API y suscripción) y proveedores compatibles con OpenAI, skills en memoria y búsquedas de sonidos en internet guardadas en `cache/`. **Varias canciones abiertas a la vez, en pestañas**: cada canción se abre en su pestaña (proyecto nuevo, abrir archivo, GitHub, Mis proyectos, importadas y generadas); cambia con un clic o Alt+1…9 (⌘⇧[ ] en la app de Mac), cierra con × y solo pregunta si hay cambios sin guardar. El menú Archivo abre `.tidal` de tu disco y de GitHub, uno al lado del otro. Solo suena la pestaña de delante. **Maestro ve lo que acabas de descargar**: los samples, instrumentos, loops y motores de synth nuevos se leen del disco en cada mensaje (los más nuevos primero, marcados NUEVO durante 2 horas), así Maestro ya no dice que no tienes un sonido que acabas de bajar; y los sonidos cargados mientras SuperDirt aún arrancaba ya no se pierden. **Versiones más rápidas y fiables**: los instaladores se construyen una sola vez por versión y se arregla la caché de compilación de Linux y Windows.

## 0.9.1

- **Tidal Studio route for Maestro**: when your composition plugin brings `mc-tidal-studio` (music-composition-skills 1.2.0+), a skills route written for this app, Maestro loads it with every message instead of the plugin's generic index, plus the genre skill that best fits your request. The Skills panel shows it as «Tidal Studio route».

**Español:** **Ruta de Tidal Studio para Maestro**: cuando tu plugin de composición trae `mc-tidal-studio` (music-composition-skills 1.2.0 o posterior), una ruta de skills escrita para esta app, Maestro la carga en cada mensaje en lugar del índice genérico del plugin, más la skill de género que mejor encaje con lo que pides. El panel de Skills la muestra como «Ruta Tidal Studio».

## 0.9.0

- **Instrument library with 600+ specific instruments** (harpsichord, pizzicato double bass, Steinway, sitar, celesta…), by category with real photos, pre-listen, on-demand downloads from freely licensed sound sets, and notes mapped to the real recordings.
- **Add your own instruments**: SoundFont (.sf2), SFZ in a zip, recordings with the note in the name, or a single sound.
- **Synth engines**: 15 new built-in synths, plus one-button install of sc3-plugins, Mi-UGens (Plaits, Braids, Rings) and VSTPlugin for Surge XT and Vital.
- **Wikimedia photos**: find a freely licensed photo for any instrument and pin it as a card in the studio's instrument row. Maestro also picks specific instruments from the library.
- **Latin courses follow your composition plugin**: merengue, salsa, cumbia, reggaeton and bossa nova follow its Latin style skills, show the skill's rule on each step, and are played by real instruments from the library, downloaded when the course starts.
- **Plugins update themselves**: at startup Tidal Studio checks GitHub for new versions of your plugins (like the music composition one) and installs them; turn it off to get an Update button instead.

**Español:** **Biblioteca con más de 600 instrumentos concretos** (clavecín, contrabajo en pizzicato, Steinway, sitar, celesta…), por categorías con fotos reales, escucha previa, descarga cuando la pides desde juegos de sonidos con licencia libre y notas tocadas con las grabaciones reales. **Añade tus instrumentos** (SoundFont, SFZ en un zip, grabaciones con la nota en el nombre o un solo sonido). **Motores de synth**: 15 synths nuevos incluidos e instalación con un botón de sc3-plugins, Mi-UGens y VSTPlugin para Surge XT y Vital. **Fotos de Wikimedia** para cualquier instrumento, que puedes fijar como tarjeta en la fila de instrumentos del estudio. Maestro también elige instrumentos concretos de la biblioteca. **Cursos latinos que siguen tu plugin de composición**: merengue, salsa, cumbia, reggaeton y bossa nova siguen sus skills de estilo latino, muestran la regla de la skill en cada paso y suenan con instrumentos reales de la biblioteca, que se descargan al empezar el curso. **Los plugins se actualizan solos**: al arrancar, Tidal Studio busca en GitHub versiones nuevas de tus plugins (como el de composición musical) y las instala; desactívalo para tener un botón Actualizar.

## 0.8.0

- **Long loops library**: drop loops, folders or a zip; tempo, bars, key and hits are detected, and you get code that fits your tempo, with variations.

**Español:** **Biblioteca de loops largos**: arrastra loops, carpetas o un zip; detecta el tempo, los compases, la tonalidad y los golpes, y te da código que encaja con tu tempo, con variaciones.

## 0.7.0

- **Import a song**: import a song (MIDI, or audio through optional Demucs/basic-pitch tools installed on first use) as the starting point for a new song, from New project → From a song or File → Import a song.

**Español:** **Importar una canción**: importa una canción (MIDI, o audio con las herramientas opcionales Demucs/basic-pitch, que se instalan la primera vez) como punto de partida de una canción nueva, desde Nuevo proyecto → Desde una canción o Archivo → Importar una canción.

## 0.6.0

- **Maestro fetches missing sounds by itself**: when a sound your song uses isn't installed, Maestro finds it in the free sample packs and downloads it to your library, ready to play.

**Español:** **Maestro descarga solo los sonidos que faltan**: si tu canción usa un sonido que no tienes, Maestro lo busca en los packs libres y lo descarga a tu biblioteca, listo para sonar.

## 0.5.0

- **Open and save Tidal files**: a File menu opens any `.tidal` / `.hs` file (each `d1…d12` or `p "name"` becomes a track; other code is kept intact as Extra code) and saves clean `.tidal` files that play in any Tidal editor, with recent files, an unsaved-changes indicator and `Ctrl/⌘+O / S / Shift+S`. Native dialogs on macOS (and a File menu in the Mac menu bar), Windows and Linux.

**Español:** **abrir y guardar archivos de Tidal**: menú Archivo que abre cualquier `.tidal` / `.hs` (cada `d1…d12` o `p "nombre"` es una pista; el resto se guarda intacto como Código extra) y guarda `.tidal` limpios que suenan en cualquier editor de Tidal, con archivos recientes, aviso de cambios sin guardar y `Ctrl/⌘+O / S / Shift+S`. Diálogos nativos en macOS (y menú Archivo en la barra de menús), Windows y Linux.

## 0.4.1

- **Each track shows its mix** (volume and EQ) in Tracks and Blocks, so you always see what is changing the sound.

**Español:** cada pista muestra su **mezcla** (volumen y ecualización) en Pistas y Bloques.

## 0.4.0

- **Pick by ear**: Maestro offers 3–4 options you can listen to over your song (live A/B) before keeping one.
- **Timeline tab**: see where each sound plays in time, calculated by Tidal and linked to its code.
- **Effects on/off**: bypass any effect without losing its value, and dismiss Maestro's ideas.
- **Cleaner errors**: a track's old errors clear on a clean play, with an × button and a "stale" marker.
- Fixes in the mixer.

**Español:** **elige de oído** entre 3–4 opciones que Maestro te deja escuchar sobre tu canción; pestaña **Línea de tiempo** (dónde suena cada sonido, calculado por Tidal y enlazado a su código); **activar/desactivar efectos** sin perder su valor y descartar ideas de Maestro; los errores viejos de una pista se limpian solos; y arreglos en la mezcla.

## Offline installer / Instalador offline

Everything is inside the installer: Tidal Studio, TidalCycles with its own Haskell (GHC), SuperCollider + SuperDirt + the Dirt-Samples sounds, and Python. **Nothing is downloaded while installing.**

| Your computer | File |
|---|---|
| Mac with Apple Silicon (M1–M5) | `TidalStudio-…-macOS-AppleSilicon.pkg` |
| Mac with Intel | `TidalStudio-…-macOS-Intel.pkg` (when present) |
| Windows 10/11 (64-bit) | `TidalStudio-…-Windows-x64-Setup.exe` |
| Ubuntu 22.04+ / Debian 12+ | `tidal-studio_…_amd64.deb` |

**macOS:** double-click the `.pkg`. The installer is not signed with an Apple Developer ID yet, so the first time macOS blocks it: open **System Settings → Privacy & Security**, scroll down and press **Open Anyway**, then run the `.pkg` again. After installing, open **Tidal Studio** from Applications.

**Windows:** run the `Setup.exe`. It is not signed yet, so SmartScreen may say "Windows protected your PC": press **More info → Run anyway**. Then open **Tidal Studio** from the Start menu.

**Linux:** `sudo apt install ./tidal-studio_*_amd64.deb` (it also installs SuperCollider from your distribution), then open **Tidal Studio** from your applications menu. With PipeWire, install `pipewire-jack` for sound.

---

**Español:** el instalador lo lleva todo dentro y no descarga nada. En Mac, haz doble clic en el `.pkg`. Como aún no está firmado por Apple, la primera vez macOS lo bloquea: ve a **Ajustes del Sistema → Privacidad y seguridad**, baja y pulsa **Abrir igualmente**, y vuelve a abrir el `.pkg`. Después abre **Tidal Studio** desde Aplicaciones. En **Windows**, ejecuta el `Setup.exe` (si SmartScreen lo frena: **Más información → Ejecutar de todas formas**) y abre Tidal Studio desde el menú Inicio. En **Linux**, `sudo apt install ./tidal-studio_*_amd64.deb` y ábrelo desde el menú de aplicaciones.
