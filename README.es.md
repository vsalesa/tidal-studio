# Tidal Studio · aprende música con tu maestro

[English](README.md) · **Español** · [Web](https://vsalesa.github.io/tidal-studio/) · [Roadmap (inglés)](ROADMAP.md)

Plataforma para **aprender música y [TidalCycles](https://tidalcycles.org) a la vez**, creando tu propia canción
en vivo con un profesor de IA ("Maestro") que te acompaña en cada paso, aunque no sepas nada de música ni de programación.

**Web: [vsalesa.github.io/tidal-studio](https://vsalesa.github.io/tidal-studio/)** (presentación, capturas y cómo instalarlo; pulsa ES para verla en español).

**Última versión: 0.38.4** · [descárgala para Mac, Windows o Linux](#una-app-de-verdad-en-tu-ordenador) · [novedades](#novedades-versión-a-versión) · [todas las versiones](https://github.com/vsalesa/tidal-studio/releases)

![Tidal Studio](docs/screenshots/es/estudio.png)

**Contenido:** [Empezar una canción](#empezar-una-canción) · [Cursos por género](#cursos-por-género) · [Maestro, tu profesor](#maestro-tu-profesor) · [Opciones de Maestro](#escucha-las-opciones-de-maestro-y-elige-una) ·
[Ayuda con tu código](#ayuda-con-tu-código-y-paleta-de-código) · [Bloques y resaltado en directo](#vista-de-bloques-y-resaltado-en-directo) ·
[Controles en el chat](#controles-y-tarjetas-en-el-chat) · [Mezcla](#pestaña-mezcla) · [Línea de tiempo](#línea-de-tiempo-cuándo-suena-cada-sonido) · [Arreglo](#arreglo) ·
[Deshacer y chat ordenado](#deshacer-historial-y-un-chat-ordenado) · [Instrumentos](#instrumentos) · [Una sola librería](#una-sola-librería-para-todos-los-sonidos) · [Cambiar un sonido](#cambiar-un-sonido-seleccionando-su-nombre) · [Biblioteca de samples](#biblioteca-de-samples) · [Maestro descarga sonidos](#maestro-descarga-los-sonidos-que-necesita) · [Loops largos](#loops-largos-una-biblioteca-que-sabe-qué-hacer-con-ellos) ·
[Skills y plugins](#skills-y-plugins) · [Cómo decide Maestro](#cómo-decide-maestro-y-su-razonamiento) ·
[Detección de IA y Diagnóstico](#conecta-tu-ia-con-detección-automática-y-diagnóstico) · [App nativa](#una-app-de-verdad-en-tu-ordenador) · [Tutorial](#tutorial-interactivo) · [Abrir y guardar archivos](#abrir-y-guardar-archivos-de-tidal) · [Canciones en pestañas](#varias-canciones-abiertas-a-la-vez-en-pestañas) · [Importar una canción](#importar-una-canción-como-punto-de-partida) · [Generar desde mi MIDI](#genera-desde-tu-midi-en-cualquier-estilo) · [MIDI de ida y vuelta](#tu-teclado-en-los-dos-sentidos-la-canción-suena-en-tu-piano) · [Audio que se recupera](#enchufar-y-desenchufar-el-audio-se-recupera) · [Guardar y compartir](#guardar-exportar-y-compartir) ·
[Novedades](#novedades-versión-a-versión) · [Instalación](#instalación-una-sola-vez)

## Qué puedes hacer

### Empezar una canción

**Nuevo proyecto en blanco, con wizard o con lluvia de ideas.** Tu proyecto actual se guarda solo en Mis proyectos.

![Nuevo proyecto](docs/screenshots/es/nuevo-proyecto.png)

En el **wizard** eliges estilo, tempo, ritmo, bajo, acordes, melodía, textura, efectos y estructura pulsando opciones (las
recomendadas para tu estilo vienen marcadas «encaja») y lo oyes en vivo mientras eliges. Termina con un resumen donde
cada línea de código está explicada.

| 1. Estilo | 2. Tempo |
|---|---|
| ![Elegir estilo](docs/screenshots/es/wizard-1-estilo.png) | ![Elegir tempo](docs/screenshots/es/wizard-2-tempo.png) |
| **3. Ritmo (hasta 3 capas)** | **4. Bajo, acordes, melodía y textura** |
| ![Elegir ritmo](docs/screenshots/es/wizard-3-ritmo.png) | ![Elegir acordes](docs/screenshots/es/wizard-4-acordes.png) |
| **5. Efectos** | **6. Estructura en el tiempo** |
| ![Elegir efectos](docs/screenshots/es/wizard-5-efectos.png) | ![Elegir estructura](docs/screenshots/es/wizard-6-estructura.png) |
| **7. Resumen con todo el código explicado** | |
| ![Resumen](docs/screenshots/es/wizard-7-resumen.png) | |

La **lluvia de ideas** te hace preguntas abiertas (¿qué quieres sentir?, ¿qué lugar imaginas?, ¿cómo cambia la
energía?…) con ejemplos para pulsar, y al final te da el **plan de tu canción**: estilo, tempo, partes y cambios concretos
para probar.

| Preguntas con ejemplos | El plan de tu canción |
|---|---|
| ![Pregunta de la lluvia de ideas](docs/screenshots/es/lluvia-pregunta.png) | ![Plan de canción](docs/screenshots/es/lluvia-plan.png) |

### Cursos por género

**Construye una canción desde cero.** Quince cursos (merengue, salsa, cumbia, reggaeton, bossa nova, jazz, funk, house,
techno, drum & bass, lo-fi, reggae y dub, boom bap, afrobeat, bachata), cada uno una clase de producción completa: el ritmo característico (güira y tambora, clave y
tumbao, dembow, two-step…), luego bajo, armonía, melodía, arreglo y mezcla. Cada paso añade pistas que ya suenan bien,
Maestro explica el *porqué* musical y el código trozo a trozo, y te propone un reto. Lista completa y fuentes en
[docs/COURSES.md](docs/COURSES.md).

| Elige un género | Cada paso: por qué suena así, el código y Maestro explicándolo |
|---|---|
| ![Cursos por género](docs/screenshots/es/cursos.png) | ![Paso de curso](docs/screenshots/es/curso-paso.png) |
| **Paso de arreglo: intro, merengue y mambo** | **Paso de mezcla y curso completado** |
| ![Arreglo del curso](docs/screenshots/es/curso-arreglo.png) | ![Curso completado](docs/screenshots/es/curso-completado.png) |

**Cursos latinos que siguen tu plugin de composición.** Merengue, salsa, cumbia, reggaeton y bossa nova siguen las skills
de estilos latinos del [plugin music-composition](https://github.com/vsalesa/music-composition-skills): cada curso dice
qué tradición toca (por ejemplo, salsa dura de Nueva York de los 70 sobre clave de son 2-3), cada paso muestra «Lo que
dice la skill» y Maestro carga esa skill cuando le preguntas por el paso. Las partes las tocan instrumentos reales de la
biblioteca (güiro, congas, bongós, claves, contrabajo, trombones, acordeón, guitarra de nailon, flauta…), que se
descargan solos al empezar el curso.

| Cada curso latino dice su tradición y su skill | La tradición y el artista de referencia, antes del primer paso |
|---|---|
| ![Cursos latinos](docs/screenshots/es/cursos-latinos.png) | ![Tradición del curso](docs/screenshots/es/curso-tradicion.png) |
| **«Lo que dice la skill» en cada paso, con instrumentos reales** | |
| ![Paso con la regla de la skill](docs/screenshots/es/curso-skill-paso.png) | |

**Escucha a un baterista real tocar el estilo.** Doce cursos (merengue, salsa, reggaeton, bossa nova, jazz, funk, house,
drum & bass, lo-fi, reggae, boom bap y afrobeat) traen una interpretación real en MIDI del [Groove MIDI Dataset](https://magenta.tensorflow.org/datasets/groove)
(Google Magenta, CC BY 4.0): bateristas profesionales grabados tocando merengue dominicano, reggaeton, bossa nova, songo
cubano, swing, funk, disco, breakbeat y hip hop. La primera vez que pulsas **Escuchar**, el estudio descarga el paquete de
MIDI (3 MB) y convierte cuatro compases en pistas de Tidal que conservan lo que lo hace humano: la fuerza de cada golpe
(`# gain`) y lo que se adelanta o se atrasa (`# nudge`, en segundos), con rejilla de tresillos para el swing. El baterista
del merengue toca el bloque de madera y las congas del curso, y el del reggaeton un bombo 808. Cada curso explica qué
escuchar, y **Añadirlo a mi canción** pone al baterista en las pistas d9 a d12 para que silencies las tuyas y compares. El
curso de reggaeton ahora acentúa el charles y adelanta el dembow como lo hace este baterista. Cumbia y techno aún no tienen
MIDI con licencia libre, así que siguen con sus patrones escritos.

| Los cursos con baterista real lo indican | Qué escuchar, con Escuchar y Añadirlo a mi canción |
|---|---|
| ![Cursos con baterista real](docs/screenshots/es/cursos-baterista-real.png) | ![Baterista real en un curso](docs/screenshots/es/curso-baterista-real.png) |
| **El baterista en tu canción: la fuerza y el tiempo de cada golpe, en código** | |
| ![Baterista real en la canción](docs/screenshots/es/baterista-real-en-cancion.png) | |

**Estilos aprendidos de canciones reales, no solo de reglas escritas.** Con reglas de estilo escritas los cursos latinos no
acababan de sonar bien, así que ahora el estudio también aprende de música real. `tools/learn_style.py` ha medido 31
canciones latinas en MIDI (3 merengues, 7 salsas, 9 cumbias y 12 bossas nova, del Lakh MIDI Dataset y de PDMX) en una
rejilla de 16 semicorcheas por compás: cuándo tocan el bajo, el piano, la guitarra y los metales, qué nota del acorde
elige el bajo en cada sitio, qué hace cada percusión y qué progresiones se repiten. Solo se guarda esa estadística
(`server/data/style_profiles.json`). No se copia ni se incluye ninguna canción. Maestro lee el perfil del género del curso
(o del estilo de tu proyecto), así sus partes siguen cómo se tocan las canciones de verdad. El curso de merengue se ha
reescrito con los datos: el bajo toca en el 1, el «y» del 2, el 3, el 4 y el «y» del 4, el piano no para de tocar
corcheas con semicorcheas de enganche, y el grave de la tambora cae en el «y» del 2 y del 4. Los bajos de salsa, cumbia
y bossa ya coincidían con lo que hacen las canciones. Para enseñarle un género con tus MIDI:
`python3 tools/learn_style.py merengue ~/mis-midi/merengue/`.

**Tu propio ejemplo.** Cada curso tiene **Cargar mi MIDI de ejemplo**: carga una canción del estilo que sea tuya o que hayas
comprado, escucha cuatro compases con todos sus instrumentos, y Maestro compara cada paso con ella.

| Tu ejemplo en el curso, junto al baterista real | |
|---|---|
| ![Tu ejemplo](docs/screenshots/es/curso-mi-ejemplo.png) | |

### Cuatro géneros nuevos, variantes de cumbia y la forma de la canción

**Ahora hay quince cursos.** Cuatro son nuevos:

- **Reggae y dub** (Jamaica): el one drop, el bajo que manda, el skank a contratiempo, el órgano burbuja y un paso de
  dub con ecos.
- **Hip hop boom bap** (Nueva York): el swing de la MPC, acordes de jazz troceados como un sample y un contrabajo que
  sigue al bombo.
- **Afrobeat** (Lagos): la batería de Tony Allen, campana y shekere, un bajo que repite, dos guitarras que se entrelazan
  y metales al unísono.
- **Bachata** (República Dominicana): güira, bongó, bajo sincopado, segunda guitarra y requinto. Va marcado como
  **beta** porque la guitarra de la biblioteca aún no se ha probado de oído. Si no te convence, elige otra de oído.

Reggae, boom bap y afrobeat traen un baterista real del Groove MIDI Dataset. Los cuatro géneros nuevos funcionan también
con **Otra versión** y con **Generar desde tu MIDI**.

![Los cuatro cursos nuevos](docs/screenshots/es/cursos-nuevos.png)

**Cumbia: elige la rama antes del ritmo.** El curso de cumbia empieza preguntando qué cumbia quieres:

- **Colombiana (costeña)**: guacharaca y maracas, llamador, tambor alegre, tambora, metales de orquesta y flauta de
  millo.
- **Sonidera (México)**: el curso de siempre.
- **Villera (Argentina)**: timbales con redobles y un teclado sintetizado.
- **Chicha (Perú)**: órgano de rock y guitarra eléctrica con trémolo que toca una melodía pentatónica andina.

Cada variante cambia el tempo, la tradición y los pasos que la distinguen. Maestro sabe cuál has elegido.

![Elige la variante de cumbia antes del ritmo](docs/screenshots/es/cumbia-variantes.png)

**Todos los cursos suben de nivel:**

- **La forma de la canción va a la partitura.** Cada curso tiene sus secciones (intro, verso, mambo, dub…). Sus pistas
  de melodía, acordes y bajo entran en la partitura según las añades, en la tonalidad del curso. El diálogo Partitura
  enseña la forma, y el `.musicxml` la guarda como marcas de ensayo que MuseScore muestra.
- **Elige un sonido de oído dentro del curso.** Cada pista que ya está en tu canción tiene **Elegir sonido de oído**.
  Abre la comparación de cuatro del [Laboratorio de sonido](#laboratorio-de-sonido-sonidos-que-aprenden), y lo que eliges
  se aprende para ese género.
- **Un aviso cuando un sonido aún no suena.** Dice qué sonidos se están descargando (con licencia libre, con
  **Descargar ahora**), cuáles se están cargando y cuáles no están disponibles.

| La forma del curso en la partitura | Elige un sonido de oído dentro del curso |
|---|---|
| ![La forma del curso en la partitura](docs/screenshots/es/curso-partitura.png) | ![Elegir sonido de oído en un curso](docs/screenshots/es/curso-sonido-de-oido.png) |

### Maestro te recuerda: memoria, tus estilos y casos musicales

**Memoria con ámbitos.** Maestro recuerda lo que le dices y lo que eliges, para **esta canción**, **este curso**,
**el género** o **siempre**. Antes de contestar lee solo lo que vale para lo que estás haciendo, lo más concreto
primero. Se abre con el botón del cerebro.

- **Díselo en el chat**: «recuerda que en house prefiero palmas con una sala corta». Un «recuerda que…» sin más se
  contesta sin IA. También apunta frases como «nunca…», «prefiero…» o «no me gusta…».
- **Aprendido de tu oído**: si eliges el mismo sonido de oído 3 veces o más para el mismo papel y género (laboratorio,
  cursos, tarjeta de cambiar sonido), se convierte en una memoria de ese género.
- **Una capa de validación**: lo muy claro (un «recuerda…» explícito, o 3+ elecciones sin otro favorito) se aprueba
  solo. Lo dudoso espera en la **Bandeja**: una preferencia dicha de pasada, algo que contradice otra memoria o un tempo
  lejos del habitual del género. Maestro no lo usa hasta que lo apruebes.
- **Un registro que se deshace**: todo lo que se añade, cambia o borra, y quién lo hizo (tú, Maestro o automático).
  Cada línea tiene **Deshacer**.

| Lo que recuerda Maestro, por ámbito | La bandeja: lo que no está claro te espera |
|---|---|
| ![Memoria por ámbitos](docs/screenshots/es/memoria.png) | ![Bandeja de memoria con los motivos](docs/screenshots/es/memoria-bandeja.png) |

| «Recuerda que…» en el chat, sin IA | El registro: cada cambio se puede deshacer |
|---|---|
| ![Recuerda que en el chat](docs/screenshots/es/memoria-chat.png) | ![Registro de memoria con Deshacer](docs/screenshots/es/memoria-registro.png) |

**Mis estilos.** Guarda una canción como estilo: su groove (las pistas de ritmo tal cual), sus papeles,
instrumentos, efectos y tempo. **No sus notas**: así haces canciones nuevas con tu sello sin repetirte. Hay tres maneras
de usarlo (también desde **Nuevo proyecto → Desde uno de mis estilos**):

- **Inspiración**: Maestro compone una canción nueva con las mismas relaciones (groove, papeles, instrumentos, tempo)
  y material nuevo.
- **Transformación**: el groove se queda y el bajo, los acordes y la melodía se escriben de nuevo en otra tonalidad,
  tempo o conjunto de instrumentos, con el generador del estudio y sin IA. **Escúchalo** antes de usarlo y pide **Otra
  versión**.
- **Copia literal**: las pistas tal cual, con sus notas. Solo si la eliges, y queda en el registro.

**Comparte estilos por GitHub**: **Compartir** sube el estilo a `styles/` en tu repositorio y copia el enlace.
Cualquiera lo pega en **Importar desde un enlace** (`usuario/repo`, un enlace a un `.json` o un enlace `raw`). Un
estilo compartido nunca lleva tus notas.

| Mis estilos | Transformar un estilo: otra tonalidad y tempo, escuchando antes |
|---|---|
| ![Mis estilos](docs/screenshots/es/mis-estilos.png) | ![Transformar un estilo](docs/screenshots/es/estilo-transformar.png) |

**Guarda opciones de Maestro como estilos.** Cada tarjeta de opción tiene **Guardar como estilo**, también las que no
elegiste. También puedes pedirlo en el chat: «guárdame las otras tres como estilos», «guarda la A y la C como estilos»,
«guarda todas», «guarda esta canción como estilo». Si se entiende cuáles, el estudio las guarda al momento y sin IA; si
no, Maestro te pregunta. La confirmación bajo la respuesta la escribe la app con lo que se guardó de verdad, así que
Maestro nunca puede decir «guardado» si no se guardó nada. Las tarjetas guardadas dicen **En Mis estilos**.

| Pídelo en el chat: se guardan de verdad, con sus nombres | Cada tarjeta dice que está en Mis estilos |
|---|---|
| ![Guárdame las otras tres como estilos](docs/screenshots/es/estilos-desde-opciones.png) | ![Opciones marcadas En Mis estilos](docs/screenshots/es/estilos-en-tarjetas.png) |

**Casos musicales.** Un caso es un problema que resolviste: el código de antes y el de después, y por qué lo
aceptaste. Al elegir una opción de Maestro aparece **Guardar como caso**. Cuando más tarde pides algo parecido, Maestro
lee tus casos más cercanos y lo resuelve a tu manera.

![Casos musicales](docs/screenshots/es/casos-musicales.png)

**Sincronizar con GitHub: cambiar de ordenador o compartirlo con alguien** (0.19). Con GitHub conectado, las memorias
aprobadas, tus estilos y tus casos se guardan en `tidal-studio/` de tu repositorio, y la sincronización va **en los dos
sentidos**:

- **Ordenador nuevo.** Instala Tidal Studio, conecta el mismo repositorio de GitHub y todo vuelve solo a los pocos
  segundos de arrancar. Si ya habías añadido algo en el ordenador nuevo no se pierde: se juntan las dos cosas.
- **Los borrados viajan.** Lo que borras (o descartas a la bandeja) aquí se borra en GitHub, y lo que borraste en otro
  ordenador se borra aquí. Cada cambio que llega de GitHub queda en el Registro y se puede deshacer.
- **Ves dónde está cada cosa.** Cada memoria, estilo y caso dice **en GitHub**, **cambio sin subir** o **solo aquí**.
  **Comparar con GitHub** te enseña qué se subiría, se traería o se borraría antes de tocar nada. Si los dos ordenadores
  cambiaron lo mismo, gana este.
- **Si falla, lo reintenta** a los 1, 5, 15 y 30 minutos, y te dice cuándo.
- **La memoria de otra persona.** En Memoria → Ajustes pega el enlace de su repositorio (`usuario/repo`). Sus memorias
  llegan a **tu bandeja** para que elijas cuáles quieres, sus casos a Casos y sus estilos a Mis estilos (las notas de sus
  canciones no viajan). Para compartir la tuya, dale el enlace de tu repositorio: tiene que ser público, o darle acceso.

La bandeja, los votos y el audio nunca van a GitHub. Puedes desactivar la sincronización.

| En un ordenador nuevo vuelve todo | Comparar con GitHub | La memoria de otra persona, a tu bandeja |
|---|---|---|
| ![Memoria recuperada en un ordenador nuevo](docs/screenshots/es/memoria-recuperada.png) | ![Comparar con GitHub](docs/screenshots/es/sincronizar-comparar.png) | ![La memoria de otra persona en la bandeja](docs/screenshots/es/memoria-compartida.png) |

**Panel de almacenamiento** (Ajustes → Almacenamiento, o Memoria → Ajustes). Muestra qué ocupa sitio en tu ordenador y
qué pasa si lo borras:

- **Se rehace solo**: la caché y el índice de canciones.
- **Se vuelve a bajar o analizar**: instrumentos de la librería, sonidos descargados, bateristas reales, pistas
  separadas y modelos de audio.
- **Apaga una función**: CLaMP 3 y las herramientas de audio.
- **Tuyo**: no se recupera, así que se borra uno a uno.

También marca lo que SuperDirt carga al arrancar, para que sepas qué hace que arranque antes. Tu aprendizaje (votos,
elecciones, memoria) no se borra desde aquí. Nada se borra solo.

![Panel de almacenamiento](docs/screenshots/es/almacenamiento.png)

### Maestro, tu profesor

- **Maestro te guía** paso a paso: estilo, ritmo, velocidad, bajo, acordes, melodía, efectos y cuándo cambia cada cosa.
- **Te explica el código**: botón «Explícame» en cada pista y «Explícame todo el código»; cada cambio llega con su
  explicación trozo a trozo y, a veces, un pequeño **reto** para que edites tú.
- **Te sugiere ideas como un productor**: «Yo le añadiría palmas en el 2 y el 4… pruébalo a ver qué te parece».
  Cada idea enseña un concepto musical (backbeat, contraste, pregunta y respuesta, mayor y menor…). Pulsas **Probar**,
  escuchas y decides: **Me lo quedo** o **Deshacer**.
- **Pre-escucha**: botón «Escuchar» en cada idea o receta: suena unos compases y vuelve sola a tu versión.
- **Recetas de estilo**: «¿Quieres que suene tipo jazz?» (también latino, techno, lo-fi, ambient). Transforma tu canción y
  te enseña **cómo lo ha hecho**: el código de antes y de después con lo nuevo resaltado y explicado.

![Receta jazz: antes y después, explicado](docs/screenshots/es/receta-jazz.png)

### Escucha las opciones de Maestro y elige una

Pide algo creativo a Maestro («añade un bajo», «más oscuro», «más energía», «sorpréndeme») y, como en una lluvia de
ideas con un productor, no cambia tu canción sin más: te propone **3 o 4 opciones distintas hechas para tu petición y tu
canción**, cada una con un título, la idea musical que enseña y su código. Si tu petición es muy vaga, primero te hace
**una** pregunta con respuestas para pulsar.

- **Escuchar** hace sonar una opción **en directo sobre tu canción**, todo el tiempo que quieras. Pulsa Escuchar en otra
  (o las teclas **1-4**) y cambia al instante; **A/B** salta entre las dos últimas que has oído; **Parar** (o **Esc**)
  vuelve a tu versión.
- **Ver el código** enseña qué cambiaría cada opción, antes y después.
- **Elegir esta** la añade a tu canción y te explica cómo ha cambiado el código; las demás se descartan.
  **Deshacer la elección** recupera las opciones.
- **Otras opciones**, **Afinar…** («la B pero más suave») o **Ninguna** piden otras nuevas a Maestro.

![Opciones de Maestro: escucha cada una sobre tu canción](docs/screenshots/es/opciones-maestro.png)

![Después de elegir: qué ha cambiado en el código](docs/screenshots/es/opciones-maestro-elegida.png)

Funciona con todos los proveedores de IA, y también sin IA (escribe «dame opciones» y las crea con sus propias ideas y
recetas de estilo). Apágalo con el interruptor **Opciones** arriba del chat si prefieres que Maestro aplique los cambios
directamente.

### Peticiones grandes: Maestro hace un plan y va paso a paso

Pide algo grande («hazme una canción de salsa entera con piano, bajo y trompetas», «convierte la canción en jazz») y
Maestro trabaja como en una lluvia de ideas con un productor: en lugar de componerlo todo de golpe, primero **diseña un
plan de 3 a 6 pasos** (ritmo, bajo, armonía, melodía, efectos, estructura) y **te lo enseña antes de tocar tu
canción**. Si le falta algo importante (estilo, ambiente…) te hace antes una pregunta.

- **Revisa el plan**: quita los pasos que no quieras (×) o pulsa **Cambiar el plan…** («añade un puente, sin trompeta»)
  y te manda otro. **Todo de golpe** se salta el plan.
- **Empezar** hace todos los pasos seguidos; **Paso a paso** se para después de cada uno para que lo escuches y
  **Sigas** cuando quieras. Cada paso se aplica a tu canción, se explica como cualquier otra respuesta y **se guarda en
  cuanto termina**.
- Mientras el plan avanza, una barra arriba del chat te dice por dónde va (2/5, el paso en el que está).

![Maestro te enseña un plan antes de tocar tu canción](docs/screenshots/es/plan-propuesto.png)

![El plan en marcha: paso 3 de 5 mientras los dos primeros ya suenan](docs/screenshots/es/plan-en-marcha.png)

**Ya no se pierde trabajo cuando la IA tarda demasiado.** Si un paso da timeout, los pasos hechos siguen en tu canción
(aunque cierres el estudio) y el plan se pausa en ese paso: **Reintentar el paso 3** repite solo ese, o **Saltar**.
Y si una petición normal es demasiado grande y da timeout, Maestro te ofrece **Hazlo por pasos** para convertirla en un
plan.

![Un paso tardó demasiado: lo demás está guardado, reintenta solo ese paso](docs/screenshots/es/plan-reintentar.png)

Y respuestas más rápidas:

- La IA solo se corta cuando lleva 5 minutos **sin mandar nada** (`"ai_timeout"` en `config.json`), no mientras sigue
  pensando o escribiendo una respuesta larga (antes, Claude con tu suscripción se cortaba a los 3 minutos).
- **Maestro guarda en caché lo que ya ha cargado o encontrado**: sus instrucciones y las skills del plan son idénticas
  en cada paso, así que Claude (con clave o con tu suscripción) y los proveedores compatibles con OpenAI las reutilizan
  de su caché de prompts en lugar de procesarlas otra vez; el panel de Razonamiento lo dice («Reutilizo N tokens…»).
  Las skills no se releen del disco en cada mensaje, y las búsquedas de sonidos en internet (índices de packs,
  resultados de Freesound, tamaños de archivo) se guardan en la carpeta `cache/` un día o una semana, así un paso o una
  sesión posterior no vuelve a buscar.

Apágalo con el interruptor **Plan** arriba del chat. Los cursos por género no usan planes: ya van paso a paso.

**Cancela lo que has enviado.** ¿Te lo has pensado mejor o tarda demasiado? Mientras Maestro piensa, pulsa **Cancelar**
en su mensaje, el botón de enviar (se convierte en un cuadrado) o **Esc**. La llamada a la IA se corta al momento (con
Claude con tu suscripción, se cierra el proceso `claude`), no se aplica ni se descarga nada y tu mensaje vuelve a la caja
para que lo cambies. Si cancelas un paso de un plan, el plan se pausa con todos los pasos hechos guardados.

![Mientras Maestro piensa: Cancelar, el botón cuadrado o Esc](docs/screenshots/es/chat-cancelar.png)

### Red de agentes: un especialista por tarea

![Pestaña Agentes](docs/screenshots/es/red-agentes.png)

Apagada por defecto (**Ajustes → Agentes**, un check). Hoy Maestro lo contesta todo con un prompt grande; con la red encendida, un **router que no usa IA** (reglas y palabras, 0 tokens) manda cada petición *clara* («baja el volumen del bombo», «más reverb a los acordes») a un **especialista** con un prompt corto, solo las pistas que necesita y su propio motor. Las peticiones grandes, las preguntas para aprender, los pasos de un plan y las dudas se quedan con **Maestro, el director general**, que también es la reserva.

![Red de agentes](docs/diagrams/maestro-agents.es.png)

- **Cinco directores** (Ritmo, Armonía y melodía, Sonido, Mezcla y espacio, Estructura y energía) son reglas simples: eligen el especialista y las pistas que ve. **Seis especialistas** hacen el trabajo. Cada petición la atiende un solo camino, nunca dos.
- **Una lista de motores por especialista**: el **modelo local** gratis, Claude Haiku, Sonnet o tu propio modelo. Si un motor no está, tarda demasiado o devuelve JSON inválido, el mismo rol lo reintenta una vez con el siguiente y después toma el mando Maestro (dos llamadas como mucho). Perfiles: *Equilibrado* (recomendado), *Ahorro máximo*, *Calidad máxima* o el tuyo.
- **Tú solo dices lo que falla.** «El bajo suena sucio»: Maestro averigua *quién* fue (las pistas, los parámetros y las palabras de los últimos cambios) y solo pregunta con un chip cuando de verdad no está claro. Un rol que falla de forma repetida recibe una **propuesta** (cambiarle el motor) que apruebas en Ajustes → Agentes; el número de fallos, la ventana y el modo (proponer, cambiar y avisar, solo registrar) son ajustes.
- **Calidad a la vista**: por rol y motor, aceptadas frente a deshechas y quejas, escaladas, velocidad, tokens gratis frente a pagados, y red apagada frente a encendida. Está en Ajustes → Agentes y en el Monitor.
- Medido sin IA con `tools/agents_bench.py`: el router eligió el rol esperado en 59 de 59 casos (escritos por nosotros, así que es solo un suelo) y el prompt del especialista pesa un 80 % menos que el de Maestro. Los tokens reales se ven en el Monitor cuando lo uses.

### Ayuda con tu código y paleta de código

**Ayuda**: ¿has editado una pista y da error o no suena como querías? Pulsa **Ayuda** (se abre sola si Tidal da error).
Elige qué querías (no suena, más fuerte, más lento, más oscuro…) o cuéntalo, y Maestro encuentra el problema (falta el
`$`, comillas o paréntesis sin cerrar, sonidos o efectos mal escritos, cosas que la dejan en silencio), te propone el
arreglo con el antes y el después, te deja **Escuchar** antes de aplicarlo y puede **volver a la versión que funcionaba**.

**Paleta de código**: 39 bloques de Tidal organizados por lo que quieres conseguir (ritmo, sonido, notas y armonía,
efectos, tiempo y estructura, azar) y por nivel (primeros pasos, intermedio, avanzado). Pulsas uno y se aplica a la pista
seleccionada; Maestro te enseña y explica el cambio, y puedes deshacerlo.

| Ayuda: Maestro encuentra el problema y propone el arreglo | Paleta de código por objetivo y nivel |
|---|---|
| ![Ayuda con el código](docs/screenshots/es/ayuda-codigo.png) | ![Paleta de código](docs/screenshots/es/paleta-codigo.png) |

**Los errores antiguos se van**: el error de una pista se borra solo en cuanto esa pista (o «Tocar todo») suena sin
errores, y con él la ayuda que Maestro abrió por ese error. Si cambias el código después de un error, el error se pone gris
y avisa de que es de una versión anterior; la × del recuadro lo borra cuando quieras.

![Borrar errores antiguos](docs/screenshots/es/borrar-errores.png)

### Vista de bloques y resaltado en directo

**Vista de bloques**: tu canción en bloques visuales anidados. Cada pista muestra lo que la transforma (antes del `$`),
lo que suena (cada paso del ciclo es una casilla, con grupos `[ ]`, alternancias `< >`, silencios `~` y repeticiones `*`)
y sus ajustes (`#`). Pulsas cualquier bloque y un **tooltip** te dice qué hace y te deja **editarlo ahí mismo**: cambiar
un paso (silencio, ×2, partir, a veces, añadir, borrar), la mini-notación, el valor de un ajuste con un deslizador, los
números de una transformación (`every 4 (fast 2)`), añadir ajustes o transformaciones, o cambiar el tempo. Suena al editar.

| Tu canción en bloques anidados | Pulsa un bloque: tooltip para editarlo |
|---|---|
| ![Vista de bloques](docs/screenshots/es/bloques.png) | ![Editar un bloque](docs/screenshots/es/bloques-editar.png) |

**Efectos, iguales en todas las vistas** (0.22). Cada efecto (`# room`, `# delay`, `# lpf`, `# crush`…) es la misma ficha
en la vista **Pistas** (debajo del código de cada pista), en **Bloques** y en la pestaña **Código** (la nueva franja
*Efectos por pista* encima del código), y la tarjeta configuradora de Maestro tiene los mismos controles. Cada ficha tiene:

- un **interruptor** para encender o apagar el efecto. Al apagarlo deja de sonar solo ese efecto y se guarda su valor, así
  que al encenderlo vuelve tal cual. En el código queda como comentario de Haskell, `{- # room 0.4 -}`, que Tidal ignora.
- su **nombre y valor**: púlsalo y se abre el editor, con lo que hace el efecto, el mismo interruptor, un deslizador, el
  valor exacto y **Quitar ajuste**.
- **+ efecto** al final de la fila añade uno nuevo (gain, lpf, hpf, room, delay, pan, crush…).

Suena al momento (con En vivo activado) y Deshacer lo recupera todo. El editor usa el aspecto claro *Partitura* de la app
en todas las vistas. En la pestaña Código, si has escrito cambios sin aplicar, las fichas esperan a que pulses **Aplicar**.

| Pistas: pulsa un efecto para editarlo | Bloques: el mismo interruptor y editor (aquí, room apagado) |
|---|---|
| ![Editar un efecto en Pistas](docs/screenshots/es/efectos-pistas.png) | ![Editar un efecto en Bloques](docs/screenshots/es/efectos-bloques.png) |
| **Código: efectos por pista encima del código** | |
| ![Editar un efecto en la pestaña Código](docs/screenshots/es/efectos-codigo.png) | |

**Ver lo que suena**: mientras suena la música se ilumina, paso a paso, el trozo del código de cada pista que está
sonando, en las vistas Pistas, Bloques y Código (como en Strudel). SuperDirt avisa a la app de cada nota que toca.

| En la vista Pistas | En la vista Bloques |
|---|---|
| ![Resaltado en Pistas](docs/screenshots/es/resaltado-pistas.png) | ![Resaltado en Bloques](docs/screenshots/es/resaltado-bloques.png) |
| **En la pestaña Código** | |
| ![Resaltado en Código](docs/screenshots/es/resaltado-codigo.png) | |

### Controles y tarjetas en el chat

**Controles en el chat (agentic UI)**: Maestro pone deslizadores, control de tempo, selector de sonido y un secuenciador
por pasos dentro de sus mensajes. Al moverlos se escribe el código Tidal en directo, así ves qué palabra cambia. Usa el
botón de deslizadores de cada pista, el botón «Ajustar con controles» o pídeselo. Hay más: `every` (hacer algo cada N
ciclos), azar (`degradeBy`, `sometimesBy`), swing, ritmos euclídeos (`bd(3,8)`), filtro en movimiento
(`# lpf (range … $ slow n sine)`), escala y octava, acordes y una **mesa de mezcla** con volumen, panorama y silencio de
todas las pistas a la vez. Cada uno enseña el código que escribe.

**Tarjeta configuradora**: pide a Maestro «una tarjeta del bajo» (o pulsa el botón de tarjeta en una pista, un bloque o
un canal de la mesa) y aparece en el chat una tarjeta con **todos los valores** de ese elemento: lo que suena, las
transformaciones y sus números, cada ajuste `#`, y el volumen y ecualizador de la pista. La «tarjeta de la canción» tiene
tempo, master y el volumen de cada pista. Las tarjetas trabajan siempre sobre la versión **actual** de la canción y se
actualizan solas cuando cambias algo en otro sitio.

| Controles en el chat | Tarjeta configuradora del bajo |
|---|---|
| ![Controles en el chat](docs/screenshots/es/controles-chat.png) | ![Tarjeta configuradora](docs/screenshots/es/tarjeta-configuradora.png) |

### Una tarjeta de mezcla que Maestro construye para ti

Dile a Maestro «el bajo suena muy fuerte y embarrado» y te responde con una **tarjeta de mezcla** de esa pista dentro del chat:
volumen, un EQ de 3 bandas con espectro estimado y un corte de graves opcional. Todo suena en directo mientras lo mueves, y la tarjeta tiene
**Solo**, **A/B con el anterior**, **Mantener** y **Deshacer**, para comparar con y sin el cambio y volver atrás cuando quieras.
La tarjeta es un componente que Maestro elige de un registro de componentes conocidos (no puede inventarse controles), y lo que haces
con ella pasa por las mismas acciones que la pestaña Mezcla.

![Tarjeta de mezcla en el chat](docs/screenshots/es/chat-tarjeta-mezcla.png)

### Volumen en cada opción e Igualar volumen

Cuando Maestro te ofrece las opciones A, B y C, la que suena más fuerte suele parecer «mejor» solo por eso. Cada opción tiene ahora su propio
**volumen** (– / +) junto a Escuchar, e **Igualar volumen (auto)** hace que todas suenen igual de fuerte para que compares el sonido, no el nivel.
Si una opción se oiría muy poco en tu mezcla, Maestro te lo dice y te sugiere cuántos dB subir (**Aplicar**).
También puedes alternar entre **Opción sola** y **En la mezcla**.

![Volumen por opción e Igualar volumen](docs/screenshots/es/chat-opciones-volumen.png)

### Modelos por rol: funciona igual con cualquier proveedor

Ajustes → Agentes tiene una tarjeta **Modelos por rol**: qué modelo atiende cada rol (Maestro con tu modelo, más el rápido, el
equilibrado y el máximo que usa la red de agentes), con Claude (tu suscripción o clave de API), un servicio compatible con OpenAI
o el modelo local. Deja un rol vacío para usar el de serie. También ves la ventana de contexto, los reintentos HTTP, las reparaciones de JSON y
si el JSON estructurado está activo. Si el prompt no cabe en la ventana, Maestro recorta primero las skills, luego el estado de la sesión y el
historial; tus instrucciones y tu mensaje no se tocan. Maestro se comporta igual con el proveedor que conectes.
La vista de estado de **Componentes** (Ajustes) lista los componentes y acciones que Maestro puede usar.

| Modelos por rol (Ajustes → Agentes) | Componentes y acciones |
|---|---|
| ![Modelos por rol](docs/screenshots/es/modelos-por-rol.png) | ![Vista de estado de componentes](docs/screenshots/es/estado-componentes.png) |

### Autotune: Maestro necesita cada vez menos la IA de pago

Maestro **ajusta ahora sus propios parámetros** a partir de lo que ya pasó (el libro de uso de IA y tu opinión), de modo que más órdenes
las resuelven reglas simples, luego el modelo local gratis, y Claude queda como último recurso (*quitar andamios*). **Ajustes → Autotune**:

- **Modo**: *Apagado*, *Aprobación* (predeterminado: Maestro propone, tú apruebas) o *Automático* (solo aplica solo lo de riesgo bajo; el riesgo alto y los cambios de motor siempre preguntan).
- **Interrupciones y frecuencia**: cuántas tarjetas, desde qué riesgo, solo en momentos tranquilos, silenciar una regla; ejecutar cada N peticiones, a diario, cada semana o a demanda (di «ejecuta autotune»).
- **Tarjeta en el chat**: antes → después, la evidencia, el efecto esperado y el riesgo, con Aprobar, Descartar, ¿Por qué? y No volver a preguntar. Tras aplicar ves la observación, un veredicto con gráfico y **Deshacer** (o di «deshacer último ajuste»).
- **Versiones de parámetros**: cada cambio es una versión numerada; compara dos cualesquiera, mira el impacto de cada una, restaura (una versión nueva, nada se reescribe). **Monitor → Autotune** tiene gráficos de Salud, Cronología, Versiones y Tokens gastados.
- **Recetas y caché desde tu uso**: las respuestas repetidas que aceptaste pasan a ser recetas probadas que se sirven sin IA; las preguntas de enseñanza idénticas se responden desde una caché.
- **Seguridad**: una puerta determinista revisa cada cambio; las metas congeladas (objetivos de latencia, umbrales de calidad, reglas de la pasarela, el tope de 2 llamadas, los límites de tus datos) no se tocan nunca; un valor inventado por un LLM jamás se aplica; todo se puede deshacer.

| Ajustes → Autotune | Una tarjeta en el chat |
|---|---|
| ![Ajustes de Autotune](docs/screenshots/es/autotune-ajustes.png) | ![Tarjeta de Autotune en el chat](docs/screenshots/es/autotune-chat.png) |

| Monitor → Autotune: Salud | Versiones de parámetros e impacto |
|---|---|
| ![Salud de Autotune](docs/screenshots/es/autotune-salud.png) | ![Versiones de Autotune](docs/screenshots/es/autotune-versiones.png) |

### Las canciones de versiones anteriores se actualizan al abrirlas

Las canciones guardadas con la 0.37 o anteriores se actualizan al formato nuevo **al cargarse** (desde disco, GitHub, una pestaña restaurada o una copia).
Tidal Studio guarda antes una **copia de seguridad**, muestra una barra («Canción actualizada al formato 0.38… Copia guardada») con un botón **Deshacer**, y
rechaza cualquier cambio que alterara cómo suena la canción. Una canción guardada con una versión más nueva también se abre; lo que esta versión no
conoce se conserva y se ignora.

### Pestaña Mezcla

Mesa con fader de volumen (dB) y **ecualizador** de 3 bandas (graves 200 Hz, medios 1 kHz, agudos 4 kHz) en cada pista,
silencio y solo, y un canal **Master** para toda la canción. No toca el código de tus pistas: al sonar añade `# amp` y
`# eqlow / eqmid / eqhigh` (lo verás como una línea `-- mezcla` en la pestaña Código).

![Mezcla](docs/screenshots/es/mezcla.png)

Para que no te pierdas, cada pista con mezcla enseña una etiqueta **Mezcla** en **Pistas** y en **Bloques** (por
ejemplo «Mezcla · Graves −3 dB», y Master o Solo cuando aplican). Te recuerda que eso se añade al sonar y no está en su
código; púlsala para ir a la tira de esa pista en la pestaña Mezcla. Los valores negativos se escriben entre paréntesis,
`# eqlow (-3)`, porque Tidal lee `eqlow -3` como una resta.

![Etiqueta de mezcla en cada pista en Pistas](docs/screenshots/es/etiqueta-mezcla-pistas.png)

![Etiqueta de mezcla en Bloques](docs/screenshots/es/etiqueta-mezcla-bloques.png)

### Línea de tiempo: cuándo suena cada sonido

Tidal te dice *cada cuánto* pasan las cosas (`"bd*2 [~ sn]"`, `every 4 (fast 2)`, `(3,8)`…), y eso cuesta imaginarlo.
La pestaña **Línea de tiempo** dibuja *dónde* cae cada golpe: el tiempo va de izquierda a derecha (cada columna grande
es un ciclo, un compás de 4 tiempos, con líneas para los tiempos y las semicorcheas), una fila por sonido y, en las
pistas melódicas, una fila por nota, como un piano roll. Cada bloque es un golpe y su largo es lo que dura.

- **Exacta, la calcula el propio Tidal.** El estudio le pide a TidalCycles (`queryArc`, en un GHCi aparte que no suena)
  las notas de cada pista, así que los polímetros, `euclid`, `every`, `off`, `jux`, las máscaras del arreglo… se dibujan
  tal y como van a sonar. Las pistas llevan la etiqueta **Tidal**. Sin motor usa una calculadora aproximada en el
  navegador (etiqueta **≈ aprox.**).
- **Cada golpe apunta a su código.** Pasa el ratón por un bloque y se ilumina el trozo del código que lo produce (en el
  código de la pista y en una ficha con el compás y el tiempo en que cae y cuánto dura), y también los demás golpes de
  ese mismo trozo. Pasa el ratón por un trozo del código y verás todos sus golpes. Pulsa para fijarlo, y **Ir a este
  trozo en Pistas** lo selecciona para que lo cambies.
- **El azar** (`sometimes`, `?`, `degradeBy`…) se marca: los dados de Tidal son fijos en cada ciclo, así que lo que ves
  es lo que sonará en esos compases.
- Elige de 1 a 16 ciclos, haz zoom, avanza compás a compás y activa **Seguir lo que suena**: mientras toca, una línea
  avanza y los golpes que suenan se encienden.

- **Tiempo real.** Bajo el número de cada compás la regla muestra el **mm:ss** en que empieza, y el selector de compases
  muestra el tramo de tiempo visible, ambos calculados con los BPM de la canción (1 ciclo = 4 tiempos).

![Línea de tiempo](docs/screenshots/es/linea-de-tiempo.png)

![Línea de tiempo con tiempo real bajo cada compás](docs/screenshots/es/linea-de-tiempo-tiempo.png)

![Línea de tiempo: un golpe y el código que lo produce](docs/screenshots/es/linea-de-tiempo-nota.png)

![Línea de tiempo: un trozo de código y todos sus golpes](docs/screenshots/es/linea-de-tiempo-codigo.png)

### Arreglo

La pestaña Arreglo muestra todas las pistas a lo largo de 8, 16 o 32 compases. Pinta en qué compases suena cada pista
(escribe `mask "<…>"`) o parte de un preset: entrar por capas, drop, break, pregunta y respuesta.

![Arreglo](docs/screenshots/es/arreglo.png)

### Deshacer, historial y un chat ordenado

**Deshacer, rehacer e historial (rollback)**: cada cambio de la canción queda guardado. Botones deshacer/rehacer
(Ctrl/Cmd+Z, Ctrl/Cmd+Shift+Z) y un **Historial** para volver a cualquier versión anterior.

![Historial de la canción](docs/screenshots/es/historial.png)

**Un chat ordenado**: el botón «Limpiar chat» (arriba a la derecha del panel de Maestro) vacía la conversación sin tocar
tu canción, y el botón «Recuperar el chat» la devuelve. «Ocultar» pliega las ideas de Maestro para dejar más sitio al chat
(el navegador recuerda tu elección; «Mostrar» las vuelve a enseñar).

| «Ocultar» las ideas de Maestro para tener más chat | «Limpiar chat»: la canción se queda y el chat puede volver |
|---|---|
| ![Ocultar ideas](docs/screenshots/es/ocultar-ideas.png) | ![Limpiar chat](docs/screenshots/es/limpiar-chat.png) |

**Descarta las ideas que no te gusten**: la × de cada idea de Maestro la quita. El navegador lo recuerda (también al
recargar), su hueco lo ocupa la siguiente idea y Maestro sabe cuáles has descartado para no volver a proponerlas, ni otras
casi iguales. «Recuperarlas» lo deshace.

![Descartar ideas](docs/screenshots/es/descartar-ideas.png)

### Instrumentos

**Fotos reales de instrumentos** (con licencia libre, de Wikimedia Commons, ver [CREDITS.md](CREDITS.md)): una batería en
la que pulsas cada pieza (bd, sn, hh, ho, toms, crash, aro) para oírla y aprender su nombre en Tidal, eliges sus pasos y
la añades; piano, bajo, guitarra, saxo, trompeta, marimba y kalimba con un teclado en pantalla que escribe tu melodía como
código. Cada componente del catálogo tiene además su propio icono.

| Batería: pulsa una pieza y aprende su nombre | Instrumentos con teclado |
|---|---|
| ![Batería](docs/screenshots/es/instrumentos-bateria.png) | ![Saxo](docs/screenshots/es/instrumentos-saxo.png) |

### Biblioteca de instrumentos: más de 600 instrumentos concretos

Como GarageBand, pero para Tidal: un clavecín, un contrabajo en pizzicato, un Steinway B, una celesta, un sitar, un
theremin, un órgano de iglesia, un koto… **634 instrumentos concretos** en 21 categorías (pianos, teclados, órganos,
música antigua, láminas, guitarras, bajos, cuerdas, metales, maderas, voces, del mundo, percusión, synths
solistas/pads/bajos/teclados/efectos, motores de synth, efectos de sonido y los tuyos). Ábrela con el botón del altavoz
de arriba o con la tarjeta **600+ Biblioteca**. Busca en español o en inglés, filtra por descargados o por fuente, y pulsa
cualquier tarjeta para **escuchar las grabaciones de verdad** antes de descargar nada. Cada instrumento pesa unos pocos MB
y solo se descarga cuando lo pides.

Elige una versión (el mismo instrumento de distintos juegos de sonidos, o articulaciones como arco y pizzicato), toca el
teclado para escribir una melodía y pulsa **Añadir como pista**: tienes el código de Tidal
(`n "c5 e5 g5" # s "harpsichord_fluid"`) y se toca con notas igual que un synth, porque cada nota usa la grabación real
más cercana. Las grabaciones vienen solo de juegos con licencia libre: VSCO 2 Community Edition y VCSL (CC0), el piano
de cola Salamander (CC BY) y los juegos General MIDI FluidR3, MusyngKite y FatBoy (CC BY / CC BY-SA). Los créditos se
escriben en `samples/CREDITS.md` al descargar.

| Por categorías: escúchalo y añádelo | Busca con tus palabras |
|---|---|
| ![Biblioteca de instrumentos](docs/screenshots/es/biblioteca-instrumentos.png) | ![Buscar: contrabajo](docs/screenshots/es/biblioteca-buscar.png) |

**Tus propios instrumentos.** Arrastra un **SoundFont (.sf2)** y elige qué sonidos importar (las notas sostenidas se
desenrollan para que duren), un **.zip con un SFZ**, una carpeta de **grabaciones con la nota en el nombre**
(`Violin_C4.wav`, `060.wav`) o **un solo sonido** afinado desde la nota que elijas. Aparecen en **Mis instrumentos** y
también se tocan con notas.

**Motores de synth.** Además de 15 synths nuevos incluidos (Rhodes, órgano, cuerdas, pad, metales, coro, Juno, acid,
wobble…), la página **Motores de synth** instala plugins gratuitos con un botón: **sc3-plugins**, **Mi-UGens**
(Plaits, Braids y Rings de Mutable Instruments: 16 + 16 + 6 modelos en la biblioteca) y **VSTPlugin**, con el que
SuperDirt toca **Surge XT** (sus sonidos de fábrica aparecen en la biblioteca) y **Vital**. Tidal tiene los parámetros
que necesitan: `d1 $ n "c e g" # s "plaits" # engine 5 # timbre 0.3 # harm 0.5 # morph 0.6`.

| Añade los tuyos: SoundFont, SFZ, grabaciones | Motores de synth con un botón |
|---|---|
| ![Importar un SoundFont](docs/screenshots/es/biblioteca-importar.png) | ![Motores de synth](docs/screenshots/es/biblioteca-motores.png) |

**Una foto para cada instrumento, y fíjalo como componente.** Cada instrumento muestra una foto real de Wikimedia
Commons. Pulsa **Foto de Wikimedia** para buscar otra en Commons: solo salen fotos con licencia libre (CC0, dominio
público, CC BY, CC BY-SA) y la que elijas se guarda con su autor y licencia, que siempre se muestran debajo. Pulsa
**★ Fijar** y el instrumento se convierte en una tarjeta de la fila de instrumentos del estudio, junto al piano y la
batería, lista para abrirla con un clic.

| Elige una foto de Wikimedia Commons | Fijado como tarjeta en el estudio |
|---|---|
| ![Buscar foto en Wikimedia](docs/screenshots/es/biblioteca-wikimedia.png) | ![Instrumento fijado](docs/screenshots/es/biblioteca-fijado.png) |

**Maestro también los conoce.** Pide «un clavecín en los acordes» o «un contrabajo en pizzicato» y Maestro usa el
instrumento exacto de la biblioteca. Si es pequeño lo descarga al momento; si es grande, te pregunta antes.

### Una sola librería para todos los sonidos

Ya no hay diferencia entre los sonidos que trae Tidal Studio y los que has descargado: **todo está en una sola Librería**
(la abren los botones de los libros y del altavoz de arriba). Dirt-Samples, los sintes de SuperDirt, los más de 600
instrumentos de la biblioteca, lo que has subido, Freesound, los packs, lo que descargó Maestro, tus loops largos e
incluso tu teclado MIDI salen en la misma lista, con el mismo buscador (en español o inglés, con o sin tildes: «organo»
encuentra todos los órganos) y los mismos botones: **escuchar**, **descargar** (un clic, con su tamaño) y **añadir** a tu
canción. Filtra por tipo (golpes, instrumentos, sintes, loops, motores), por familia o por lo que está listo, por
descargar o es tuyo. De dónde viene es solo una etiqueta pequeña. Si un sonido tuyo se llama igual que uno incluido,
suena el tuyo y la Librería lo avisa. Los archivos siguen donde estaban; solo cambia cómo los ves.

![Una sola librería: todos los sonidos en la misma lista](docs/diagrams/library.es.png)

![La Librería: incluidos y descargados en una sola lista](docs/screenshots/es/libreria.png)

### Cambiar un sonido seleccionando su nombre

Haz doble clic (o selecciona) el nombre de un sonido en tu código, como `superpiano` o `bd`, en una pista o en la
pestaña Código. Aparece una tarjeta: **«Cambiar superpiano por…»**, con sonidos parecidos de tu librería (misma familia,
mismo papel, etiquetas y registro parecidos): primero los que ya tienes y luego los que se bajan en un clic. Si ninguno
te convence, **busca**. Pulsa ▶ para escuchar cada opción y elige: **solo aquí**, **en esta pista** o **en toda la
canción**. Si hace falta descargarlo, se descarga primero, y **Deshacer** lo devuelve como estaba. Los números de muestra
como `bd:3` se quedan al cambiar un golpe por otro, y la tarjeta avisa cuando un golpe pasa a ser un instrumento afinado
(o al revés). **Más ideas de Maestro** le pide a tu IA tres alternativas y por qué.

| Sonidos parecidos, primero los que tienes | O busca en toda la librería |
|---|---|
| ![Cambiar superpiano por sonidos parecidos](docs/screenshots/es/cambiar-instrumento.png) | ![Buscar otro sonido](docs/screenshots/es/cambiar-instrumento-buscar.png) |

### Biblioteca de samples

Sonidos por tipo (bombos, cajas, platos, percusión, breaks, bajos, melódicos, pads, voces, FX, sintes). Escúchalos,
úsalos en una pista nueva o ponlos en la pista seleccionada manteniendo el ritmo. Sube tus archivos (WAV, AIFF, FLAC, OGG)
o **busca en Freesound** (clave API gratuita) filtrando por licencia; lo descargado queda listo para Tidal y los créditos
de los sonidos CC BY se apuntan en `samples/CREDITS.md`. La pestaña **Packs** explora packs de la comunidad en GitHub
(unas 70 cajas de ritmos, Uzu drumkit, VCSL, un piano de cola, SP-12, mridangam, o cualquier `github:usuario/repo` con un
`strudel.json`): escucha, instala un sonido o una caja de ritmos entera. **Los packs instalados y los sonidos de Freesound
se cargan en SuperDirt al momento**, sin reiniciar el motor. En tus samples ves la **forma de onda**, arrastras para elegir
un trozo, lo escuchas y lo usas (`# begin … # end …`). Maestro conoce tu biblioteca y puede usarla.

| Sonidos incluidos por tipo | Packs online: cajas de ritmos enteras |
|---|---|
| ![Biblioteca de samples](docs/screenshots/es/biblioteca-samples.png) | ![Packs online](docs/screenshots/es/packs-online.png) |
| **Buscar en Freesound por licencia** | **Forma de onda y recorte** |
| ![Buscar online](docs/screenshots/es/samples-online.png) | ![Recorte](docs/screenshots/es/recorte-samples.png) |

### Maestro descarga los sonidos que necesita

Si tu canción sonaría mejor con algo que aún no tienes (un cencerro de verdad, crujido de vinilo, una marimba, un piano
de cola…), **Maestro lo busca en internet él solo**. Solo elige sonidos con licencia libre: packs de la comunidad (VCSL
CC0, Uzu drumkit de dominio público, piano Salamander CC BY, mridangam CC BY-SA, sin clave) y, si has puesto una clave
gratuita, Freesound (CC0 y CC BY). Descarga el sonido, apunta los créditos en `samples/CREDITS.md`, lo carga en SuperDirt
y lo usa en el código, todo antes de que te llegue la respuesta. En el chat ves qué ha descargado: su nombre en Tidal, de
dónde viene, la licencia, un botón **Escuchar** y **Otro sonido** para cambiarlo por el siguiente resultado.

Los paquetes grandes (muchos archivos o varios MB, como un piano entero) no se bajan sin preguntarte: pulsa
**Descargar** o contesta «descárgalo». Si no aparece nada con licencia libre, Maestro usa un sonido parecido que ya
tienes para que la canción siga sonando. Funciona con cualquier proveedor de IA (va dentro de la respuesta de Maestro, no
depende de una IA concreta) y también en las opciones para escuchar. Se apaga con **Samples web**, encima del chat. Sin IA,
escribe «descarga un sample de marimba».

| Descargado y ya sonando | Paquete grande: Maestro pregunta antes |
|---|---|
| ![Maestro descargó un cencerro y crujido de vinilo](docs/screenshots/es/samples-web.png) | ![Pregunta antes de descargar un piano de cola](docs/screenshots/es/samples-web-permiso.png) |

### Loops largos: una biblioteca que sabe qué hacer con ellos

Los loops completos que descargas (una base de reggaetón de 4 compases, un bajo, un riff de piano) no son golpes: en Tidal
hay que estirarlos a tu tempo o se desfasan y se pisan. Abre la biblioteca en **Loops largos** y **suelta tus loops en
cualquier parte del estudio**: archivos sueltos, **carpetas enteras** o un **.zip** con un pack (WAV, AIFF, FLAC, OGG,
MP3), con barra de progreso. Cada loop pasa a ser un sonido, se carga en SuperDirt al momento y se **analiza**: tempo (del
nombre del archivo, «95BPM», o escuchando los golpes), número de compases, tonalidad (si es melódico), tipo (batería,
bajo, melodía, acordes, voz, textura) y dónde cae cada golpe (bombo, caja o platos). Si algo sale mal detectado, corriges
a mano el BPM, los compases, la tonalidad o el tipo.

Cada loop enseña su forma de onda, sus etiquetas y cómo encaja en tu canción («ya va a tu tempo», «+6% de velocidad,
+0.9 semitonos» o «a medio tempo»), ordenados por cercanía a tu tempo. **Escuchar** lo toca en el navegador al tempo de tu
canción. **Añadir como pista** escribe el código correcto, y las tijeras abren cuatro formas de usarlo, cada una explicada:

- **Al tempo**: `loopAt 4 $ chop 32 $ s "dembow" # cut 1`. `loopAt` hace que dure justo 4 ciclos (compases) de tu
  canción, `chop` lo mantiene sincronizado aunque empieces a mitad y `# cut 1` evita que una vuelta se pise con la siguiente.
- **Variaciones** para no repetir: `splice 16 "<[0 1 … 15]!2 [… [12 12] [13 13] …] […]>"` toca dos veces el original,
  luego un relleno y una versión con trozos cambiados.
- **Un trozo**: eliges compases y sale `# begin 0.25 # end 0.5`.
- **Trozos**: pulsas los trozos (con color según lo que tienen: bombo, caja, platos) para oírlos y montar tu propio orden.

**Maestro conoce tus loops** con su tempo, compases, tonalidad y golpes, y recibe el código listo. Si alguna vez escribe
un loop «a pelo» (`s "dembow"`), el estudio le añade `loopAt` y `# cut 1`. Cuando descarga un loop de internet lo pide al
tempo (y la tonalidad) de tu canción, lo analiza en cuanto llega y lo ajusta al tempo. «Buscar loops en mi biblioteca»
analiza los sonidos largos que ya tenías. Sin ffmpeg, los MP3/OGG los decodifica el navegador para el análisis.

| Suelta loops: archivos, carpetas o un zip | Variaciones para no repetir |
|---|---|
| ![Loops largos cargados y analizados](docs/screenshots/es/loops-cargador.png) | ![Variaciones con splice](docs/screenshots/es/loops-variaciones.png) |
| **Monta tu propio orden con los trozos** | **En la canción, a tu tempo** |
| ![Vista de trozos](docs/screenshots/es/loops-trozos.png) | ![Loops como pistas](docs/screenshots/es/loops-pista.png) |

### Skills y plugins

Maestro carga **skills** de música (`SKILL.md`, el mismo formato que las Agent Skills de Claude) y debajo de cada
respuesta muestra cuáles cargó y cuáles usó. Instala más skills, o **plugins y marketplaces de Claude Code** enteros,
pegando un enlace de GitHub en el panel de Skills: sus skills se suman a las de Maestro y sus comandos funcionan en el chat
como `/nombre`. Detalles en [Skills](#skills) y [Plugins](#plugins) más abajo.

| Debajo de cada respuesta: qué skills se cargaron y cuáles se usaron | El panel de Skills: activar, cargar siempre, ver, instalar |
|---|---|
| ![Skills en el chat](docs/screenshots/es/skills-en-chat.png) | ![Panel de skills](docs/screenshots/es/panel-skills.png) |
| **Plugins: un plugin de Claude Code entero desde un enlace de GitHub** | |
| ![Panel de plugins](docs/screenshots/es/panel-plugins.png) | |

**Skills a la carta** (0.20). Maestro ya no manda las skills enteras en cada mensaje. Trocea cada skill y sus archivos
de referencia por secciones y, en cada mensaje, manda solo la introducción y las secciones que encajan con lo que pides
(y con el paso del curso), elegidas con una búsqueda local en tu ordenador, sin IA. El catálogo lista solo las skills
que pueden encajar, y la ruta que se carga siempre manda solo su parte para este paso. Debajo de cada skill cargada va
el índice de las secciones que no se han mandado: si Maestro de verdad necesita una, la pide y le llega en una segunda
llamada, solo entonces. Con las skills incluidas se mandan **un 55 % menos de caracteres de skills** por mensaje.
Debajo de cada respuesta ves cuántas secciones de cada skill se cargaron y cuál pidió Maestro; el monitor RAG enseña los
caracteres enviados al lado de lo que habría costado mandarlas enteras, y **Límites del enrutador → Cómo cargar las
skills** vuelve a cargarlas enteras.

| Debajo de la respuesta: secciones cargadas y la que pidió Maestro | Monitor RAG: caracteres de skills enviados frente a enteras |
|---|---|
| ![Skills a la carta en el chat](docs/screenshots/es/skills-a-la-carta.png) | ![Skills en el monitor RAG](docs/screenshots/es/monitor-skills.png) |

**Seis skills más incluidas, y un índice de skills que se queda** (0.21). Tidal Studio trae seis skills MIT más, solo
texto: **music-evaluate** y **music-compose** (evaluar un borrador, decir primero lo más flojo, conservar lo que
aprobaste) y **arrangement-advisor**, **melody-writer**, **hook-writer** y **prosody-checker** (letras; viene apagada).
Cada tarjeta dice de dónde viene, su licencia y el commit exacto; una skill cuyos archivos no coinciden con el
manifiesto queda en cuarentena y nunca se manda. Las skills se buscan en un **índice persistente** (SQLite FTS5 en la
carpeta de datos de la app): se pone al día solo cuando cambia una skill, sobrevive a los reinicios (7 ms en comprobarse
al arrancar) y se puede reconstruir desde el panel; los Markdown siguen siendo la fuente. Maestro recibe secciones
pequeñas **con la sección padre y las excepciones de las que dependen** («nunca cruces la clave» viaja con el tumbao del
bajo), las palabras musicales en español se traducen al inglés de las skills, y el presupuesto es de unos 2.000 tokens
(3.500 si la petición toca varias pistas). En un banco de 60 peticiones llegó la sección correcta en 59 de 60 (0.20: 49),
con las excepciones en el 100 % de los casos que las necesitan (0.20: 50 %), con un tamaño parecido. Si suena mejor lo
decide tu oído: la escucha a ciegas A/B está lista para tus votos.
Maestro ya no depende de tu Claude Code global: usa los plugins que la app descarga en `my-plugins/`, y la CLI de
Claude se ejecuta aislada de las skills de `~/.claude`, así que puedes desinstalar el plugin de tu Claude y seguir
usándolo en Maestro.

| Panel de Skills: el índice y de dónde viene cada skill | Las nuevas skills incluidas (prosody-checker viene apagada) |
|---|---|
| ![Índice de skills](docs/screenshots/es/skills-indice.png) | ![Skills incluidas](docs/screenshots/es/skills-incluidas.png) |
| **Debajo de la respuesta: secciones enviadas, y las que llevaron contexto** | **Monitor RAG: cada sección, por qué se mandó y sus tokens** |
| ![Secciones con contexto en el chat](docs/screenshots/es/skills-contexto.png) | ![Índice en el monitor RAG](docs/screenshots/es/monitor-indice.png) |

**Tus propios cambios cuentan como candidatos a memoria** (0.21). Cambiar tú el sonido de una pista (en Bloques, en el
código o en el selector de sonido) cuenta igual que elegirlo de oído: 3 veces el mismo sonido para el mismo papel y
género se convierte en una memoria de ese género. Y si eliges una y otra vez el mismo tipo de opción entre las de
Maestro (la más sencilla, la más lenta, la de menos capas…), Maestro te propone una memoria, que siempre espera en tu
**Bandeja** a que decidas.

### Cómo decide Maestro, y su razonamiento

Cada respuesta que se ha apoyado en una skill empieza con **Cómo lo he decidido**: una fila por decisión musical
(estilo, ritmo, tempo, bajo, armonía, melodía, instrumentos, efectos, mezcla, estructura) con la skill que consultó,
la regla o el consejo que sacó de ella y lo que hizo con él (pista, valor, código). Solo pueden salir skills cuyo
contenido se cargó de verdad para ese mensaje, así que no puede inventarse una regla a partir del nombre. Pulsa una
skill para abrirla.

Mientras sale **Maestro está pensando…**, una línea gris muy tenue, **Pensando**, enseña qué está haciendo, como en un
harness de programación: lee tu canción, qué skills ha elegido y por qué, a quién pregunta y el razonamiento de Claude
según llega. Púlsala para desplegarla; después de la respuesta se queda debajo del mensaje como **Razonamiento**. Con
clave de API de Anthropic usa el thinking adaptativo en modo resumido; con tu suscripción de Claude lee la salida
`stream-json` del comando `claude`; los modelos compatibles con OpenAI enseñan su `reasoning_content` si lo devuelven.
Los proveedores que no comparten su razonamiento solo muestran los pasos.

| Cómo lo he decidido | Razonamiento |
|---|---|
| ![Cómo lo he decidido](docs/screenshots/es/decisiones-skills.png) | ![Razonamiento](docs/screenshots/es/razonamiento.png) |

### Conecta tu IA, con detección automática y Diagnóstico

En **Ajustes** eliges un endpoint compatible con OpenAI, una clave de API de Anthropic o **Claude con tu suscripción**. Con
tu suscripción, el estudio encuentra el comando `claude` que usa tu terminal y te enseña lo que ha detectado: ruta,
versión, si tienes la sesión iniciada, modelo por defecto, endpoint y clave de API. **Automática** elige la conexión
adecuada por ti (tu plan si tienes sesión iniciada; si no, lo mismo que tu terminal). Si Maestro no responde, pulsa
**Diagnóstico**: revisa paso a paso el entorno de tu terminal, el comando `claude`, la sesión, el modo de conexión, el
modelo y una prueba real, te dice cómo arreglar lo que falla, y **Probar modelos** prueba cada modelo para que pulses
**Usar** en uno que funcione. **Copiar informe** te da un resumen en texto con las claves ocultas. Detalles en
[Configurar la IA](#configurar-la-ia).

| Detectado en este ordenador | Diagnóstico y Probar modelos |
|---|---|
| ![Detección de Claude](docs/screenshots/es/deteccion-claude.png) | ![Diagnóstico](docs/screenshots/es/diagnostico.png) |

### Temas: 158 looks, la misma app

**Ajustes › Aspecto** tiene 158 temas. Elige uno y toda la app cambia de look (colores, tipografía, esquinas, forma de los
botones, bordes, sombras, trazo de los iconos) mientras la estructura, la barra superior, los iconos de música y las
fotos de instrumentos se quedan exactamente igual. **Partitura** es el de serie. Doce temas **angulares** usan esquinas
rectas e iconos angulares. Hay filtros de claros y oscuros y un buscador; la elección se recuerda. Los temas se generan
a partir de tokens de sistemas de diseño (Apache-2.0, ver `web/themes/NOTICE.md`) con `tools/gen_themes.py`; cada uno lleva el nombre de su sistema (Apple, Spotify, Linear…) y sin logotipos: **son temas no oficiales, sin relación con esas marcas**. Cada uno tiene
el contraste del texto comprobado, y las fuentes van incluidas (licencias libres), así que todo funciona sin conexión.

| Ajustes › Aspecto | Un tema angular |
|---|---|
| ![Selector de temas](docs/screenshots/es/temas-selector.png) | ![Tema angular](docs/screenshots/es/tema-angular.png) |

| Un tema oscuro | Un tema redondo |
|---|---|
| ![Tema oscuro](docs/screenshots/es/tema-oscuro.png) | ![Tema redondo](docs/screenshots/es/tema-redondo.png) |

### Una app de verdad en tu ordenador

Tidal Studio se instala como **app nativa** con todo dentro (TidalCycles, SuperCollider, los sonidos, Python): se abre en
su propia ventana, sin Terminal, arranca el motor de sonido en segundo plano y lo para al cerrarla. Descarga el
instalador para tu sistema (versión 0.38.0; las nuevas aparecen en la [última versión](https://github.com/vsalesa/tidal-studio/releases/latest)):

| Sistema | Descarga | Después |
|---|---|---|
| **Mac** (Apple Silicon) | [TidalStudio-0.38.0-macOS-AppleSilicon.pkg](https://github.com/vsalesa/tidal-studio/releases/download/v0.38.0/TidalStudio-0.38.0-macOS-AppleSilicon.pkg) | [Pasos en Mac](#lo-más-fácil-el-instalador-para-mac-con-todo-dentro) |
| **Windows** 10/11 (x64) | [TidalStudio-0.38.0-Windows-x64-Setup.exe](https://github.com/vsalesa/tidal-studio/releases/download/v0.38.0/TidalStudio-0.38.0-Windows-x64-Setup.exe) | [Pasos en Windows](#windows-el-instalador-con-todo-dentro) |
| **Linux** (Ubuntu 22.04+, Debian 12+) | [tidal-studio_0.38.0_amd64.deb](https://github.com/vsalesa/tidal-studio/releases/download/v0.38.0/tidal-studio_0.38.0_amd64.deb) | [Pasos en Linux](#linux-ubuntu-2204-debian-12-el-paquete-deb) |

### Tidal Studio se actualiza solo

Cuando sale una versión nueva, la app te avisa: al arrancar y cada 12 horas mira las
[versiones en GitHub](https://github.com/vsalesa/tidal-studio/releases) y te enseña una tarjeta con las novedades.
**Actualizar ahora** descarga el instalador de tu ordenador (el `.pkg` de Apple Silicon en el Mac, `Setup.exe` en
Windows, el `.deb` en Linux) con barra de progreso y lo comprueba con el SHA-256 que publica GitHub. **Instalar y
reiniciar** cierra Tidal Studio, ejecuta el instalador (el Mac te pide tu contraseña y Windows, permiso) y abre la
versión nueva. Tus canciones, samples, plugins y ajustes no se tocan, y antes se hace una copia ([tus datos, a salvo](#tus-datos-a-salvo-en-cada-actualización)). **Más tarde** esconde la tarjeta hasta mañana y
**Saltar esta versión**, hasta la siguiente.

| Hay una versión nueva | Descargando, con progreso |
|---|---|
| ![Actualización disponible](docs/screenshots/es/app-update.png) | ![Descargando la actualización](docs/screenshots/es/app-update-download.png) |

| Lista: un clic la instala y vuelve a abrir | Ajustes › Actualizaciones |
|---|---|
| ![Lista para instalar, con las novedades](docs/screenshots/es/app-update-ready.png) | ![Ajustes de actualizaciones](docs/screenshots/es/app-update-settings.png) |

En **Ajustes › Actualizaciones** ves tu versión, puedes **Buscar actualizaciones** a mano (en el Mac también desde el
menú **Tidal Studio › Buscar actualizaciones…**) y desmarcar **Buscar versiones nuevas sola** para que no mire nunca
por su cuenta. Si usas Tidal Studio desde la carpeta del código, solo te avisa de la versión nueva: actualiza con
`git pull`.

### Tus datos, a salvo en cada actualización

Desde la 0.25 tus datos tienen **su propia carpeta, fuera del programa**, así que una actualización puede cambiar el
programa entero sin tocar lo tuyo: `~/Library/Application Support/Tidal Studio/data` en Mac,
`%LOCALAPPDATA%\Tidal Studio\data` en Windows y `~/.local/share/tidal-studio/data` en Linux (`data/` dentro de la
carpeta si lo ejecutas desde el código fuente). Las carpetas se llaman por lo que guardan, igual que en GitHub:
`songs/`, `memory/`, `sounds/`, `knowledge/` y `backups/`, además de `config.json`, `samples/`, `recordings/`,
`my-skills/` y `my-plugins/`. La primera vez que arranca la 0.25 mueve lo que las versiones anteriores guardaban
dentro de la copia del programa, sin pisar nada.

- **Una copia antes de cada actualización** y la primera vez que arranca una versión nueva, antes de abrir ninguna
  base de datos. Las bases se copian coherentes aunque la app esté abierta, cada archivo se comprueba con SHA-256 y se
  guardan las 5 últimas.
- **Restaurar** en **Ajustes → Almacenamiento → Tus datos a salvo**: se aplica al volver a abrir la app y antes guarda
  tu estado actual, así que también se puede deshacer. **Hacer copia ahora** hace una cuando quieras.
- **Tus canciones también en archivo** en `songs/<nombre>/` (`song.tidal`, `song.json`, `song.musicxml`, como en
  GitHub). Si la ventana pierde «Mis proyectos» (otro puerto, un perfil nuevo, una reinstalación), el estudio las
  recupera solo.

| Ajustes → Almacenamiento → Tus datos a salvo | «Mis proyectos» recuperados de tu carpeta de datos |
|---|---|
| ![Copias y restaurar en el panel de almacenamiento](docs/screenshots/es/datos-a-salvo.png) | ![Canciones recuperadas de la carpeta de datos](docs/screenshots/es/canciones-recuperadas.png) |

### Cuántas pistas: 12 de serie, hasta 64

Una canción arranca con **12 pistas**, de `d1` a `d12`: el arranque estándar, suficiente para todos los cursos (la
batería de referencia usa las cuatro últimas). Desde la 0.25.1 el número es un ajuste: **Ajustes → Límites → Pistas**, de 12 a 64.
El estudio escribe entonces su arranque de TidalCycles con `d1`…`dN` y arranca SuperDirt con un canal de efectos
(«orbit») por pista, más uno para el teclado MIDI. Cada orbit tiene su reverb y su delay siempre encendidos, así que
más pistas gastan más CPU aunque estén calladas: 16 va bien en cualquier ordenador reciente, más de 32 solo si de verdad
las necesitas. Al guardar, el sonido se reinicia unos segundos; Maestro, la importación de MIDI y los archivos `.tidal`
siguen el número nuevo.

| Ajustes → Límites → Pistas |
|---|
| ![El número de pistas en Ajustes, con lo que cuesta en CPU](docs/screenshots/es/numero-de-pistas.png) |

### Todos los límites, configurables

Todos los demás topes del estudio también son un ajuste, en **Ajustes → Límites** (desde la 0.25.1), agrupados por lo
que afectan: lo que Maestro lee en cada mensaje (samples e instrumentos que ve, presupuestos de skills y de
conocimiento, largo de cada memoria, tiempo máximo de una respuesta), los archivos que puedes abrir o subir (.tidal,
MIDI, audio, packs de loops, plugins), el sonido (largo de las notas de instrumentos importados, segundos que mide Sound
Lab, compases de la batería real, ciclos de la línea de tiempo) y las canciones (las que se recuperan de tu carpeta de
datos, sincronización con GitHub, pasos de deshacer). Los valores de serie son los de siempre; cada número tiene un
mínimo y un máximo seguros, un botón **De serie** al lado y **Restablecer todos los límites** al final. Subir un límite
da más margen a cambio de más memoria, más tokens o respuestas más lentas. Cada ajuste (estos y el resto de
Ajustes) se aplica al pulsar **Guardar**, sin reiniciar la app.

| Ajustes → Límites |
|---|
| ![Todos los límites del estudio en Ajustes, cada uno con su valor de serie](docs/screenshots/es/limites.png) |

### Tutorial interactivo

La primera vez que abres el estudio, Maestro te enseña todo en 22 pasos cortos (tocar la batería, añadir pistas, efectos,
controles en el chat, ideas, recetas, bloques, arreglo, código, biblioteca…). Cada paso espera a que lo hagas, y puedes
repetirlo desde el botón del birrete.

![Tutorial](docs/screenshots/es/tutorial.png)

### Abrir y guardar archivos de Tidal

El menú **Archivo** abre y guarda archivos normales de TidalCycles (`.tidal`, `.hs`) estén donde estén en tu ordenador,
así puedes llevar canciones de Tidal Studio a cualquier editor de Tidal (Pulsar, VS Code, Vim…) y al revés.

- **Abrir…** (`Ctrl/⌘+O`) lee el archivo y convierte cada `d1 $ …` … `d12 $ …` y cada `p "nombre" $ …` en una pista. Un
  comentario corto justo encima de un patrón se usa como nombre de la pista, `setcps` se convierte en el BPM y los
  patrones dentro de un bloque `do` también se separan en pistas. Lo que no es una pista (definiciones con `let`,
  `once`, imports, comentarios de bloque…) se guarda **intacto** en la tarjeta **Código extra**, encima de las pistas,
  y se evalúa antes que ellas al pulsar Tocar todo. Las líneas `hush` se quitan (aquí eso lo hace el botón Silencio).
- **Guardar** (`Ctrl/⌘+S`) y **Guardar como…** (`Ctrl/⌘+Shift+S`) escriben un `.tidal` limpio que suena en cualquier
  editor de Tidal: la mezcla va como líneas `# amp … # eqlow …`, las pistas silenciadas van comentadas y una línea de
  comentario (`-- tidal-studio: {…}`) recuerda el nombre, el tipo de cada pista, el solo y el master, para que al
  volver a abrirlo no se pierda nada.
- **Archivos recientes**, un indicador de **guardado / cambios sin guardar** encima del nombre de la canción (y un
  punto en el botón Archivo) y un aviso **¿Guardar los cambios?** antes de cerrar un archivo con cambios.
- Usa los diálogos de tu sistema: los paneles nativos en la app de Mac, el diálogo de archivos de Windows y
  zenity/kdialog en Linux. En un navegador normal usa el selector de archivos del navegador, o te deja escribir la
  ruta donde guardar.

| Menú Archivo con recientes | ¿Cambios sin guardar? |
|---|---|
| ![Menú Archivo](docs/screenshots/es/archivo-menu.png) | ![Aviso de guardar cambios](docs/screenshots/es/archivo-sin-guardar.png) |

![Un archivo de Pulsar abierto como pistas, con su definición let en Código extra](docs/screenshots/es/archivo-abierto.png)

### Varias canciones abiertas a la vez, en pestañas

Cada canción que abres tiene **su propia pestaña**, como en un navegador o un editor de código, así puedes tener abiertos
a la vez un trabajo a medias, un `.tidal` de tu disco y una versión de GitHub, y saltar de una a otra.

- **Todo se abre en una pestaña nueva**: Archivo → **Abrir archivo…** (de tu disco), **Abrir desde GitHub…**, un archivo
  reciente, **Mis proyectos**, **Nuevo proyecto**, un curso por género o una canción importada. Tu canción actual sigue
  abierta en su pestaña. Si abres algo que ya está abierto (el mismo archivo, la misma canción de GitHub), te lleva a su
  pestaña.
- **Cada pestaña guarda su canción**: pistas, código, Bloques, Mezcla, arreglo, el chat de Maestro, el historial para
  deshacer y el archivo al que pertenece. Solo suena la pestaña de delante: al cambiar se para la canción anterior y,
  con En vivo activado, suena la nueva.
- **Cierra** una pestaña con su **×** (o con el botón central del ratón, o Archivo → **Cerrar archivo / Cerrar
  pestaña**). Si su archivo tiene cambios sin guardar, la pestaña muestra un punto y antes pregunta **Guardar / No
  guardar / Cancelar**. La canción sigue en Mis proyectos, así que cerrar una pestaña nunca pierde trabajo.
- El icono de cada pestaña dice dónde vive la canción: una hoja si es un archivo de tu disco, una nube si es de GitHub,
  una nota si está guardada en este navegador. Pasa el ratón por una pestaña para ver su ruta completa. El **+** del
  final empieza una canción nueva.
- Atajos: `Alt+1…9` salta a una pestaña y `Ctrl+Alt+←/→` a la anterior o la siguiente. En la app de Mac, `⌘T` pestaña
  nueva, `⌘W` cerrar pestaña y `⌘⇧[` / `⌘⇧]` para moverte entre pestañas.
- Las pestañas abiertas vuelven la próxima vez que abras el estudio.

![Cuatro canciones abiertas en pestañas: dos proyectos, un archivo del disco y otro con cambios sin guardar](docs/screenshots/es/pestanas.png)

| Menú Archivo: abrir del disco o de GitHub, cerrar el archivo | Cerrar una pestaña con cambios sin guardar |
|---|---|
| ![Menú Archivo con Abrir desde GitHub y Cerrar archivo](docs/screenshots/es/pestanas-menu-archivo.png) | ![Guardar los cambios antes de cerrar la pestaña](docs/screenshots/es/pestanas-cerrar.png) |

### Importar una canción como punto de partida

**Nuevo proyecto → Desde una canción** (o **Archivo → Importar canción**) coge una canción que te guste y la convierte
en la base de una canción **nueva** tuya.

- **MIDI (`.mid`)**, rápido y exacto: cada pista MIDI se convierte en una pista de Tidal. La batería (canal 10 de
  General MIDI) se separa en bombo, caja y palmas, platillos y toms; bajo, acordes y melodía pasan a patrones
  `note "…" # s "…"` con nombres de nota (`a3`, `[f5,a5,c6]`). Las notas se cuadran a la rejilla más sencilla que
  encaja, para que el código se lea bien (`s "bd*2"`, `s "[~ sn]*2"`), y cada compás es un ciclo (`<compás1 compás2 …>`).
- **La receta de la canción**: tempo, compás, tonalidad, progresión de acordes con grados (`i bVI bIII bVII`), groove
  (recto o con swing, cuántos bombos) y estructura (bloques de 4 compases que se repiten: `A B A B`). Se importa la
  **canción entera** por defecto (sin límite de largo) y una barra de estado dice cuánto ha entrado («Canción completa
  importada: 24 compases»); pulsa una parte de la estructura, o elige el compás de inicio y cuántos compases, para
  cargar solo un trozo.
- **Crear una canción nueva inspirada en esta**: Maestro recibe la receta con la orden de *transformar, no copiar*:
  conserva el tempo, el groove, el tipo de progresión y la energía, escribe una melodía nueva, cambia acordes,
  instrumentos o tonalidad y te explica qué ha tomado prestado y qué ha cambiado. Sin IA te da una lista de pasos para
  hacerla tuya. **Estudiarla tal cual** solo carga las pistas para que pulses Explícame en cada una.
- **Audio (mp3, wav, flac, ogg, m4a, aiff)**, aproximado: la primera vez ofrece instalar herramientas libres que
  funcionan sin internet (~1-2 GB, en `~/.tidal-studio/audio-tools`). Primero separa batería, bajo, voz y el resto,
  luego **basic-pitch** (Spotify) pasa cada parte a notas y **librosa** encuentra el pulso. El resultado se cuadra a los
  compases y los acordes se escriben con nombres de acorde de Tidal (`a4'minor f4'major`). Es un esqueleto para estudiar
  y reinventar, no una copia exacta.
- **Dos separadores; eliges en cada canción:**
  - **Calidad: MSST** ([Music-Source-Separation-Training](https://github.com/ZFTurbo/Music-Source-Separation-Training)
    de ZFTurbo, MIT) con su modelo **SCNet XL** para batería, voz y el resto, y Demucs para el bajo. El modelo (214 MB)
    se descarga la primera vez que lo usas. Recomendado en Apple Silicon (va por la GPU con MPS) y en ordenadores con
    tarjeta NVIDIA.
  - **Rápido: Demucs** (Meta) para todo. Recomendado en ordenadores sin tarjeta gráfica, donde MSST tarda unas 6 veces
    lo que dura la canción.
  - Si MSST falla en tu ordenador, usa Demucs él solo. Si ya tenías instaladas las herramientas de audio, Tidal Studio te ofrece actualizarlas.

  Cómo lo elegimos: con 8 canciones del conjunto de prueba de MUSDB18 (SDR mediano en dB, más es mejor), SCNet XL separó
  mejor que Demucs la batería (9,0 frente a 6,8), la voz (11,9 frente a 9,5) y el resto (5,5 frente a 4,8), pero peor el
  bajo (6,2 frente a 8,8). Por eso el bajo sale de Demucs. BS-RoFormer puntuó un poco más (media 8,5 frente a 8,1), pero
  su modelo pesa 527 MB y es un 40 % más lento.

  | Elige el separador | Separando con MSST |
  |---|---|
  | ![Elegir MSST o Demucs, con el tiempo que tardará](docs/screenshots/es/importar-separador.png) | ![MSST separando los instrumentos, con su progreso](docs/screenshots/es/importar-audio-msst.png) |
- Todo se queda en tu ordenador. Si la canción no es tuya, úsala para estudiar y publica lo que crees, no la copia.

| La receta de la canción y sus pistas | Desde un mp3 o wav |
|---|---|
| ![MIDI importado: tempo, tonalidad, acordes, estructura y pistas](docs/screenshots/es/importar-resultado.png) | ![Audio importado: acordes y bajo recuperados](docs/screenshots/es/importar-audio.png) |

**Canción entera:** un MIDI se importa completo por defecto, y la barra de estado dice cuántos compases han entrado. Elige un número en *Compases* si solo quieres un trozo.

![Canción entera: los 24 compases del MIDI convertidos](docs/screenshots/es/importar-cancion-entera.png)

![La canción importada como proyecto nuevo, con las ideas de Maestro para hacerla tuya](docs/screenshots/es/importar-estudio.png)

### Genera desde tu MIDI, en cualquier estilo

**Nuevo proyecto → Generar desde mi MIDI** (o **Archivo → Generar desde mi MIDI**) coge un MIDI tuyo, se queda con las
partes que elijas y escribe el resto en el estilo que quieras. Funciona sin conexión y sin IA, y luego Maestro puede variarlo.

1. **Sube tu MIDI** (expórtalo desde GarageBand, Logic, MuseScore o Ableton) y elige los compases (1-16).
2. **Elige un estilo**: merengue, salsa, cumbia, reggaeton, bossa nova, jazz, funk, house, techno, drum & bass o lo-fi.
3. **Elige qué te quedas**: tu **melodía** (nota por nota, con un instrumento del estilo), tus **acordes** (tocados como
   los toca el estilo, con séptimas en jazz, bossa, funk, house y lo-fi), tu **bajo**, tu **batería** y tu **tempo**.
   Lo que tu MIDI no tiene en ese trozo sale en gris.
4. **Generar**: la batería sale del curso de género, el bajo y el acompañamiento usan los ritmos medidos en canciones
   reales tocados sobre tus acordes (el bajo del merengue salta raíz-quinta y se acerca al acorde siguiente, el de la
   salsa hace el tumbao y se adelanta al acorde siguiente…), y si no te quedas tu melodía, la nueva se escribe como
   pregunta y respuesta: el compás 1 pregunta, el 2 contesta, el 3 repite la pregunta sobre su acorde y el 4 cierra.
   Si no te quedas tus acordes, usa la progresión típica del estilo en tu tonalidad (en la relativa menor o mayor
   cuando el estilo lo pide).
5. Cada pista dice de dónde sale (**de tu MIDI**, **del estilo**, **nuevo**) y por qué. **Escucha**, prueba **Otra
   versión** (otra melodía y otra variación del patrón) o **Cambiar estilo**, y **Usar esta versión** cuando te guste.
   Maestro te cuenta qué ha hecho con cada pista y te ofrece **Conviértela en una canción entera** (intro, estrofa,
   estribillo, puente y final con un plan) o **Generar otra versión**.

**Sin estilo es el valor por defecto (0.32):** tu MIDI vuelve tal cual, entero y con todas sus pistas; elige un estilo solo si quieres que lo reescriba.

![Generar desde mi MIDI: sin estilo por defecto](docs/screenshots/es/midi-generar-sin-estilo.png)

En los cursos por género, **Hacer mi MIDI Merengue** (o el estilo del curso) hace lo mismo con tu MIDI de ejemplo.
El resultado de importar una canción también tiene **Generar en un estilo…**.

| 1. Sube tu MIDI | 2. Estilo y qué te quedas |
|---|---|
| ![Generar desde mi MIDI: subir](docs/screenshots/es/midi-generar-subir.png) | ![Elige un estilo y qué te quedas de tu MIDI](docs/screenshots/es/midi-generar-estilo.png) |
| **3. Tu versión, pista a pista** | **4. En el estudio, con Maestro** |
| ![Las pistas generadas: de tu MIDI, del estilo o nuevas, y por qué](docs/screenshots/es/midi-generar-resultado.png) | ![La canción generada en el estudio, explicada por Maestro](docs/screenshots/es/midi-generar-estudio.png) |
| **Desde un curso de género** | |
| ![Hacer mi MIDI Merengue en el curso](docs/screenshots/es/midi-generar-curso.png) | |

### Toca tu teclado MIDI: suena y se convierte en código de Tidal

Enchufa tu piano o teclado MIDI (USB; uno «class compliant» con cable USB-B a USB-C no necesita drivers) y pulsa
**Teclado MIDI** en la barra de arriba. Se abre un panel abajo del estudio:

- **Suena al momento** con el sonido que elijas (superpiano, Rhodes, órgano, pads, sintes, los instrumentos que has
  fijado en la biblioteca o cualquier sonido que ya use tu canción). SuperCollider escucha el teclado y toca cada nota
  por SuperDirt, así que funciona también en la app de Mac. Elige el **teclado**, el **canal**, la **octava** (− / +,
  o Z y X) y quita **Que suene** si tu piano ya suena por sí mismo.
- **¿Sin teclado a mano?** Pulsa las teclas de la pantalla o toca con las del ordenador (A W S E D F T G Y H U J K = do a do).
- **Grabar**: con cuenta atrás y metrónomo o, si tu canción está sonando, desde su siguiente compás y a su tempo, para
  que lo que tocas encaje. **Mientras tocas, el código de Tidal se va escribiendo** debajo del teclado.
- **Parar y traducir**: tu toma se convierte en pistas de Tidal, una por mano (**Mano izquierda** y **Mano derecha**,
  o todo en una pista), cuadradas a la rejilla más sencilla que encaja (negras, corcheas, semicorcheas o tresillos;
  puedes cambiarla, y el BPM), con la tonalidad y los acordes que ha encontrado. El pedal de sustain alarga las notas
  como en un piano de verdad.
- **Convertir lo que acabo de tocar**: no hace falta haber pulsado Grabar. Coge tu última frase.
- Después: **Escuchar**, **Añadir a mi canción**, **Pregúntale a Maestro** (añade las pistas y Maestro te explica lo
  que has tocado, en música y en código, y te propone cómo seguir), **Generar en un estilo…** (tu toma pasa a
  [Genera desde tu MIDI](#genera-desde-tu-midi-en-cualquier-estilo)), **Canción nueva con esto** o descárgala en **.mid**.

¿Todavía sin piano? `python3 tools/virtual_midi.py` toca una frase con un teclado virtual (con `--fake-song` simula
además una canción sonando, y con `--port` crea un puerto MIDI virtual de verdad, con `pip install mido python-rtmidi`).

| 1. Tu teclado, en directo | 2. Grabando, el código mientras tocas |
|---|---|
| ![El panel del teclado MIDI ilumina las notas que tocas](docs/screenshots/es/midi-teclado.png) | ![Grabando a compás con la canción, con el código de Tidal en directo](docs/screenshots/es/midi-grabando.png) |
| **3. Traducido a Tidal, mano a mano** | **4. Maestro te lo explica y propone cómo seguir** |
| ![Mano izquierda y derecha como pistas de Tidal, con tonalidad y acordes](docs/screenshots/es/midi-traducido.png) | ![Las pistas en la canción y Maestro explicando lo que has tocado](docs/screenshots/es/midi-maestro.png) |

### Tu teclado en los dos sentidos: la canción suena en tu piano

El MIDI ahora va y vuelve. En el panel del teclado MIDI, abre **Enviar a mi teclado** y elige la **salida** (tu piano),
el **canal** y, si quieres, el **sonido del teclado** (piano, piano eléctrico, órgano, cuerdas… de la lista General
MIDI). Después:

- **Pulsa una pista** para que suene con el sonido de tu teclado (su código pasa a `# s "midi" # midichan 0`); púlsala
  otra vez para volver al sonido del estudio. Maestro también conoce `s "midi"`.
- **Reloj y start/stop**: el arpegiador, la batería o el secuenciador de tu teclado siguen el tempo de la canción
  (24 pulsos por negra), arrancan con **Tocar todo** y paran con **Silencio**.
- **Silencio** manda además *All Notes Off*, así nada se queda sonando en tu piano. Si oyes cada nota dos veces,
  desactiva *Local Control* en tu teclado.

![Tu teclado y Tidal Studio hablan en los dos sentidos](docs/diagrams/midi-roundtrip.es.png)

![Enviar a mi teclado: salida, canal, sonido del teclado, reloj y pistas](docs/screenshots/es/midi-enviar.png)

### Enchufar y desenchufar: el audio se recupera

Enchufar un teclado, unos auriculares o una tarjeta de sonido USB podía dejar el estudio mudo. Ahora:

- El teclado **se detecta solo** al enchufarlo (se mira cada 2 s) y te avisa; al desenchufarlo, **se sueltan las notas y
  el pedal que tenías pisados** y la grabación no las alarga.
- Desactivar **Que suene**, o cambiar de teclado o de canal, corta lo que estaba sonando.
- Tu teclado suena en **su propio canal de SuperDirt**, así ya no le cambia la reverb ni el delay a `d12`.
- En Mac el motor **ya no abre ninguna entrada de audio** (Tidal Studio no graba del micrófono), que era la causa
  habitual de «Mismatched sample rates» cuando macOS cambiaba la entrada a un aparato nuevo.
- Si cambian las salidas de sonido o el motor de audio se para, una barra ofrece **Reconectar audio**, con la **salida**
  que quieras (se recuerda). Solo se reinicia SuperCollider: Tidal conserva tu canción y vuelve a sonar sola.

![Reconectar el audio después de enchufar algo](docs/screenshots/es/aviso-audio.png)

### Guardar, exportar y compartir

- **GitHub**: guarda cada versión de tu canción como un commit en un repositorio tuyo (`song.tidal`, `song.json`,
  `README.md`), mira el historial y abre cualquier versión antigua desde Mis proyectos → GitHub.
- **Exportar**: descarga la canción como archivo `.tidal`, copia un **enlace para compartir** (toda la canción va en la
  URL; al abrirlo se carga como proyecto nuevo) o **Exporta** lo que suena a un WAV en `recordings/` con el botón Exportar: eliges cuántos ciclos, ves cuánto dura un ciclo y una pasada entera de la canción, y la app toca desde el principio, graba justo eso y para sola (sin empezar/parar a mano).

  ![Diálogo Exportar](docs/screenshots/es/exportar.png)
- **Mis proyectos**: tus canciones se guardan solas y puedes abrirlas o borrarlas desde la carpeta.

![GitHub: cada guardado es una versión](docs/screenshots/es/github-versiones.png)

### Tus canciones en GitHub: ruta remota, subir varias a la vez y crear las nuevas allí

- **Una canción abierta desde GitHub enseña dónde vive en GitHub**, `usuario/repo/songs/nombre`, en su pestaña y encima
  del título, nunca una ruta de tu ordenador, aunque también tengas un `.tidal` con el mismo nombre. Si ese archivo
  está abierto, sigue en su propia pestaña. `Ctrl+S` / `⌘S` en una canción de GitHub guarda una versión nueva en GitHub.

![Una canción abierta desde GitHub enseña su ruta en GitHub](docs/screenshots/es/github-ruta-remota.png)

- **Ajustes → GitHub** tiene dos cosas nuevas: «Crear las canciones nuevas directamente en GitHub» y «Subir canciones
  desde mi ordenador…».

![Ajustes → GitHub: crear allí las canciones nuevas o subir las de tu ordenador](docs/screenshots/es/github-ajustes.png)

- **Subir canciones desde mi ordenador**: eliges una carpeta, marcas los `.tidal` / `.hs` que quieras y los subes todos
  de una vez. Cada archivo pasa a ser una canción en `songs/<nombre>/` con su propio commit (con su código extra, `let`
  y definiciones). Si el repositorio ya tiene una canción con ese nombre, se sube como `<nombre>-2`, así no se pisa nada.

![Eliges una carpeta y marcas las canciones que quieres subir](docs/screenshots/es/github-importar.png)

- **Eliminar los archivos locales después de subirlos**: un archivo solo se quita cuando GitHub ha confirmado la subida
  *y* la canción leída de vuelta desde GitHub es idéntica, y solo si no lo has tocado mientras tanto. Va a la Papelera,
  así que puedes recuperarlo. Una pestaña que tenía ese archivo abierto pasa a ser la canción de GitHub.

![Todas las canciones subidas y las copias locales en la Papelera](docs/screenshots/es/github-importar-hecho.png)

- **Crear las canciones nuevas directamente en GitHub**: con esta casilla marcada, cada canción nueva, empieces como
  empieces (en blanco, asistente, lluvia de ideas, un curso, un MIDI o un audio…), se crea en tu repositorio en cuanto
  tiene su primera pista.

![Una canción nueva creada en GitHub en cuanto tiene una pista](docs/screenshots/es/github-crear-nuevas.png)

### Bloquea lo que te gusta: Maestro no puede cambiarlo

Debajo de cada pista, el botón del candado abre una fila de opciones: bloquea la **pista entera** o solo una parte:
**Ritmo**, **Notas**, **Sonido**, **Efectos** o **Mezcla**. El candado junto al BPM bloquea el tempo. Maestro, las
ideas, las opciones y los cursos no pueden cambiar lo bloqueado: la app revisa cada propuesta antes de aplicarla, y el
servidor quita lo que toca una pista bloqueada entera o el BPM antes de que lo veas. Tú sí puedes editarlo todo a mano:
el candado protege tu decisión de los cambios automáticos, no de ti. Si la canción cambió mientras Maestro pensaba, su
propuesta llega como opción en vez de aplicarse.

![Candados: el bombo entero, y solo el ritmo y el sonido de las palmas](docs/screenshots/es/candados.png)

![Las opciones que tocaban el bombo bloqueado o el BPM se han descartado](docs/screenshots/es/opciones-bloqueadas.png)

### A/B a ciegas: tu oído es el juez

En la tarjeta de opciones de Maestro, pulsa **A ciegas**: se esconden los nombres y el código, las opciones se barajan
como X, Y, Z y votas solo con el oído (teclas 1-4 para cambiar, y un motivo si quieres). Luego Maestro te dice cuál era.
Cada voto, cada opción que eliges y cada elección que deshaces se guarda **en tu ordenador** (código y contexto, nunca
audio). El botón de la oreja de la barra superior abre **Escucha**: tus contadores, la **línea base** (nota del 1 al 5
por género y qué le falta, para medir si cada versión suena mejor) y **Exportar JSONL**, un dataset limpio para entrenar
algún día un modelo propio.

![A/B a ciegas: opciones ocultas, votas de oído](docs/screenshots/es/ab-ciegas.png)

![Después del voto, Maestro te dice cuál era](docs/screenshots/es/ab-ciegas-resultado.png)

![Escucha: notas de línea base y tu dataset](docs/screenshots/es/escucha.png)

### Monitor RAG: mira qué capa respondió

**Ahorro en tokens (0.32.1).** El titular es el ahorro total del LLM en tokens; cada caja dice qué parte va con LLM (rojo) y cuál sin él (verde), y el histórico tiene una columna por capa. `~` marca las estimaciones.

![Ahorro de tokens en el Monitor](docs/screenshots/es/token-savings.png)

Maestro ahora trabaja por capas, de la más barata a la más cara: **reglas locales** (respuestas con tus propios datos
sin IA, como «¿qué canciones mías usan supersaw?»), el **índice de canciones** (una copia de solo lectura en SQLite de
tus canciones guardadas, con búsqueda de texto), **tu biblioteca**, **skills**, el **LLM** solo para lo creativo o
ambiguo, y la **validación** (candados). El botón del monitor de la barra superior las dibuja como un diagrama en vivo:
cada petición ilumina su recorrido con el tiempo, los aciertos, los tokens y la caché de cada capa, y el porcentaje de
peticiones resueltas sin LLM. Pulsa una capa para ver qué hace y su detalle. Debajo, **Límites del enrutador** ajusta
los tokens máximos, las opciones como mucho, las pistas de tus canciones que se usan como contexto, la confianza que
necesita una respuesta local, el tiempo de corte de la IA y qué capas están activas, sin tocar `config.json`.

![Monitor RAG: el recorrido de una petición por las capas de Maestro](docs/screenshots/es/monitor-rag.png)

![Una petición respondida por las reglas locales, y los límites del enrutador](docs/screenshots/es/monitor-limites.png)

La canción sigue en tu navegador (y en tus `.tidal` o en GitHub): el índice es solo una copia, que se rehace a partir de
tus canciones, en `maestro-data/` junto a la app.

### La partitura: melodía, acordes y bajo de tu canción en notación

Cada canción tiene ahora dos formas que viajan juntas: el código `.tidal` y una **partitura MusicXML** (`.musicxml`,
el formato estándar que abren MuseScore, Sibelius, Finale o Dorico). La partitura guarda la **melodía, los acordes y el
bajo**; el groove rítmico y los efectos se quedan en Tidal. Es el **cuaderno de composición de Maestro**: cuando le pides
una melodía primero escribe las notas en la partitura (un motivo, su respuesta, un clímax y una cadencia, compás a
compás) y la app las traduce a Tidal, un compás por ciclo. En un [plan](#peticiones-grandes-maestro-hace-un-plan-y-va-paso-a-paso)
cada paso añade su sección a la misma partitura. Las pistas que salen de la partitura llevan la etiqueta **partitura**.

El botón **Partitura** de la barra de arriba enseña cada parte como un piano roll, con las notas en texto, y te deja
**Descargar .musicxml** para abrirla en MuseScore, cambiarla e **Importarla** de vuelta: las pistas se regeneran. La
partitura se guarda también junto a tu archivo (`cancion.tidal` + `cancion.musicxml`), en GitHub (`song.musicxml` junto a
`song.tidal`) y en el índice de canciones.

![Maestro escribe una melodía y un bajo en la partitura](docs/screenshots/es/partitura-maestro.png)

![El diálogo Partitura: cada parte como piano roll, lista para MuseScore](docs/screenshots/es/partitura.png)

Si editas a mano una pista que sale de la partitura, la app te pregunta: **Llevar a la partitura** (lee las notas de tu
código) o **Dejarla como código libre** (la partitura deja de cambiarla y Maestro la trata como Tidal normal). El código
con trucos de Tidal que no caben en una partitura (`every`, `jux`, `|+`…) solo puede ser código libre.

![Has cambiado a mano una pista de la partitura: llévala a la partitura o déjala como código libre](docs/screenshots/es/partitura-editada.png)

Maestro solo aplica sus cambios directamente si ninguna de las pistas que tocó cambió mientras pensaba (cada pista tiene
su propia huella); si no, llegan como opción.

**Otra versión** en los cursos: en un paso con una pista de melodía, bajo o acordes, pulsa **Otra versión** y tendrás
tres versiones nuevas de esa pista, escritas con melodías de motivo y desarrollo, bajos que anticipan y nuevas
posiciones de acordes. El resto de tu canción queda congelado: escúchalas encima y elige una.

![Otra versión: tres bajos nuevos sobre el resto de la canción](docs/screenshots/es/curso-otra-version.png)

### Laboratorio de sonido: sonidos que aprenden

El **Laboratorio de sonido** (botón del matraz en la barra de arriba) enseña al estudio cómo *suena* de verdad cada
sonido, para que Maestro y el selector de instrumentos elijan por cómo suena y no solo por el nombre.

**Analizar.** Solo cuando lo pides, y todo en tu ordenador, mide el ataque, la caída, el brillo, la nota y cuánto ruido
tiene. Eliges qué analizar: la librería de instrumentos que has descargado, tus sonidos y descargas (Freesound, packs,
los de Maestro), los Dirt-Samples incluidos, las pistas separadas de las canciones que importaste y los **packs
comprados** (añade su carpeta: se miden para ti, pero nunca salen de tu ordenador ni van a datos compartidos). Los WAV
no necesitan nada; mp3, ogg, flac o aiff usan las herramientas de audio. Cada sonido tiene uno de **cuatro estados**:
en el catálogo, descargado, cargado en SuperDirt y **suena**. Maestro solo propone sonidos que suenan.

![Laboratorio de sonido: mide tus sonidos y mira cuántos suenan](docs/screenshots/es/laboratorio-analizar.png)

**Recetas.** Catorce recetas de sonido (teclado lo-fi, stab dub, sub 808, sierra ácida, campana FM, bombo de vinilo…)
como código Tidal listo: escúchalas, añade una como pista nueva o **combina dos**: *capa* (las dos a la vez),
*mezcla* (el sonido de una con los efectos de la otra) o *intermedia* (los efectos a medio camino). Guarda el resultado
en **Mis recetas**; Maestro las conoce y puede combinar recetas él mismo cuando le pides un sonido nuevo.

![Recetas: combina teclado lo-fi y stab dub en un sonido nuevo](docs/screenshots/es/laboratorio-recetas.png)

**Elige sonidos de oído.** Selecciona el nombre de un sonido en una pista: la tarjeta de cambiar sonido muestra ahora el
estado de cada opción y un botón **Comparar los 3 mejores de oído**. Te salen cuatro tarjetas sobre la misma frase de
tu pista (el tuyo y los 3 que mejor encajan y ya suenan), cada una descrita con palabras («ataque percusivo, oscuro,
nota c2»). Elige una y el estudio **aprende de tu elección** sin IA: la próxima vez ese papel en ese género pone tus
favoritos más arriba.

![La tarjeta de cambiar sonido con los cuatro estados de cada sonido](docs/screenshots/es/selector-estados.png)

![Comparar los 3 mejores de oído: tu sonido y tres que ya suenan](docs/screenshots/es/comparar-sonidos.png)

**Aprender.** Activa el **crítico automático** opcional (apagado por defecto): cada opción que te da Maestro muestra una
nota de groove, armonía y forma con una pista de una línea, para que sepas qué escuchar. Elige cada cuánto Maestro te
hace preguntas concretas (nunca, a veces, a menudo) y mira lo que el estudio ha aprendido de tus elecciones.

![Aprender: crítico, preguntas y lo que ha aprendido el estudio](docs/screenshots/es/laboratorio-aprender.png)

![El crítico en las opciones de Maestro: groove, armonía y forma](docs/screenshots/es/critico.png)

**CLaMP 3 (experimental, opcional).** Desde la pestaña Aprender puedes instalar [CLaMP 3](https://github.com/sanderwood/clamp3)
en las herramientas de audio. Busca cuáles de tus canciones de un género se parecen más a la que estás haciendo y se
las da a Maestro como ejemplos. Se activa solo por género cuando ese género tiene 10 canciones tuyas o más (puedes
cambiar el número); con menos, Maestro sigue usando la búsqueda de texto y las medidas de sonido. Los packs comprados no
entran nunca. Es nuevo y aún no se ha probado en muchos ordenadores: si falla, todo lo demás funciona sin él.

### Y además

- **Tu progreso**: conceptos de código y de música que ya has usado.
- **Componentes para añadir** y **código siempre visible y editable**.
- **Español e inglés**: cambia con el botón EN/ES de la barra superior. Maestro responde en el idioma elegido.
- **Cualquier IA**: endpoint compatible con OpenAI (OpenAI, OpenRouter, Groq, DeepSeek, Mistral, Ollama, LM Studio…)
  o Claude (Anthropic). Sin IA también funciona: guía con botones, explicaciones e ideas locales.
- **macOS, Windows y Linux**: el instalador detecta tu sistema.

## Novedades, versión a versión

Cada versión tiene sus instaladores para Mac, Windows y Linux en la [página de versiones](https://github.com/vsalesa/tidal-studio/releases).

| Versión | Novedades |
|---|---|
| **0.25.3** | Cada ajuste se aplica al pulsar **Guardar**, sin reiniciar la app: límites, número de pistas (el sonido se reinicia solo), el token de GitHub de las actualizaciones y los plugins, y la copia de la memoria en GitHub en cuanto la activas. |
| **0.26.0** | **Primero, medir.** Cada petición a Maestro deja una fila en un registro persistente (`data/executions/executions.db`, incluido en las copias automáticas): qué capa respondió, tiempo, llamadas a la IA y tokens reales (entrada, salida, caché). `GET /api/ledger` da la línea base por versión (% sin IA, tokens por respuesta con IA, latencia p50/p95) para comparar cada versión con la anterior. Se guarda 365 días por defecto (Ajustes → Límites). |
| **0.26.1** | **Tiempo real y Exportar.** La [Línea de tiempo](#línea-de-tiempo-cuándo-suena-cada-sonido) muestra el tiempo real (mm:ss) bajo cada compás. El botón **Grabar** pasa a ser **Exportar**: eliges el número de ciclos, ves cuánto dura un ciclo y una pasada entera de la canción, y el archivo se genera solo (empieza en el ciclo 0 y para sola). |
| **0.26.2** | **Histórico en el Monitor.** El Monitor RAG tiene una sección nueva *Histórico (registro de tokens)* que lee el registro persistente: línea base por versión (peticiones, % sin IA, tokens por respuesta con IA, caché, p50/p95) y las últimas peticiones guardadas con sus tokens reales. |
| **0.26.3** | **Más detalle en el Monitor.** Pulsa una petición y se abre sola la capa que respondió: en lo resuelto *sin LLM* ves la regla que saltó, la fuente (índice de canciones o memoria), la confianza frente al mínimo, el número de resultados y el texto que devolvió; la capa del índice también lista lo que encontró. Las peticiones resueltas sin IA llevan la etiqueta «sin IA». |
| **0.27.0** | **Recuperar mejor, enviar menos.** Primero se midió: el corpus de pruebas pasó a 98 consultas (16 de música nuevas, 15 fuera de tema y 7 de seguimiento como «ahora más lento») y `tools/knowledge_bench.py` da Recall@5 y MRR. Frente a la 0.26.3 con el mismo corpus: Recall@5 y cobertura iguales (90,4 % / 95,9 %), y los mensajes fuera de tema que aún llevaban texto de skills bajan del 59 % al 18 % (unos 1.040 tokens de skills menos por mensaje así). Qué cambia: (1) un suelo absoluto de puntuación (Ajustes → Límites): si nada encaja bien *y* el mensaje no tiene vocabulario musical, no se envía texto de skills; (2) cada sección indexada lleva una cabecera determinista «skill · ruta de títulos»; (3) tus memorias y casos parecidos tienen su propio índice FTS5 privado y se eligen por lo que encajan con lo que pides dentro de un presupuesto de tokens (antes: las 12 más recientes); las de esta canción/curso entran siempre; (4) el Monitor muestra un **rastro de recuperación** de cada petición — regla del analizador, memorias y casos elegidos (y por qué), secciones de skills con su puntuación y lo que el suelo descartó, aciertos de la caché de búsquedas web, tokens de caché de prompt reutilizados y nuevos, llamadas al LLM — y el Histórico también lo enseña (pulsa una fila) junto al p95 del camino local (objetivo < 50 ms). El registro guarda los ids recuperados. |
| **0.27.1** | **Drill-down en el Monitor.** El rastro de recuperación es ahora un flujo de cajas conectadas (Analizador → Contexto → Memorias → Casos → Análisis de la petición → Búsqueda y suelo → Secciones enviadas → Cachés → LLM). Pulsa una caja para ver su detalle; pulsa una sección para ver por qué se eligió: BM25 del mensaje, parte del contexto de la canción, multiplicadores de papel y género, términos que coincidieron, el texto enviado y su contexto padre. *Búsqueda y suelo* lista lo encontrado pero descartado, con el motivo. Corrige además que editar una memoria o un caso sin cambiar su largo no se reindexaba. |
| **0.27.2** | **Órdenes exactas sin IA.** «Pon el tempo a 100» y «quita la pista d3» (en español o inglés) se aplican ahora en local con 0 llamadas a la IA, respetando los candados, y se pueden deshacer como cualquier cambio. Cierra el punto de la puerta de la 0.27 que faltaba («las órdenes exactas usan 0 llamadas a Claude»). El Monitor añade una barra apilada de quién respondió a las últimas peticiones (orden exacta / reglas locales / LLM) y etiqueta estas reglas. |
| **0.28.0** | **Pasarela local.** Un contrato de intención (`speech_act`, `intents`, evidencia, confianza) y un solo orden de resolución, de lo más barato a lo más caro: analizador de órdenes exactas (coste 0), después un **modelo local** opcional (Qwen2.5-1.5B con `llama-server`, solo en 127.0.0.1, carga perezosa y se descarga al estar inactivo) y solo entonces el flujo normal de skills + Claude. El modelo local solo actúa solo si hay una única orden exacta, confianza ≥ 0,8 y su evidencia aparece literal en tu mensaje; si no, o si tarda demasiado, sigue el flujo normal. **Ajustes → Modelo local** tiene un interruptor y un panel de estado (estado, tamaño, dispositivo, carga, última latencia, velocidad, llamadas entendidas/fallidas/agotadas); el Monitor añade una caja «Modelo local» con el contrato que produjo. Nuevo `tools/intent_bench.py` con 40 casos (puerta: 0 falsas ejecuciones, precisión ≥ 99 %, p95 ≤ 3 s). El instalador aún no incluye el modelo: `packaging/common/fetch_localmodel.sh` lo descarga con SHA-256 fijado cuando se fijen los hashes. |
| **0.28.1** | **Las canciones importadas ya no salen acortadas.** El MIDI puede convertir la canción entera (nueva opción «Toda la canción», hasta 256 compases; antes llegaba a 16 y por defecto 4). El MusicXML expande ritornelos y casillas 1.ª/2.ª, conserva todas las voces (las extra pasan a partes propias, p. ej. la mano izquierda del piano) y respeta los cambios de compás. |
| **0.29.0** | **Capacidades híbridas.** Las peticiones simples como «hazme un bajo de salsa en re menor», «pon un ritmo de reggaeton» o «acordes de jazz» (8 géneros, en español o inglés) se **construyen en local** con plantillas de género, con 0 llamadas a la IA, respetando candados y pistas libres, y se pueden deshacer. Si añades «más interesante», la IA se llama una vez con un prompt mínimo para rellenar solo **2 huecos creativos** (una nota de paso y el final); el anfitrión valida que solo cambian esos huecos y dentro de ±12 semitonos, y usa valores por defecto si la IA falla. **Ajustes → Capacidades** muestra cuántas se construyeron por capacidad y el reparto local / híbrida / por defecto / bloqueada; el Monitor añade una caja «Capacidad» con género, tonalidad, partes resueltas, huecos rellenados y tokens. `tools/capability_bench.py`: 24/24 combinaciones capacidad × género se completan en local (≥ 2.300 tokens de prompt evitados cada una, cota inferior). La puerta de escucha A/B a ciegas es de Victor. |
| **0.30.0** | **Learning Lab.** Lo que Maestro aprende de ti espera ahora tu decisión en **Memoria → Learning Lab**: un gráfico de embudo (lo que dijiste o elegiste → candidatas → aprobadas / descartadas / fusionadas), cada candidata con sus **pruebas** (los mensajes o elecciones de donde salió), Aprobar / Descartar / Editar con un clic, y **las memorias casi duplicadas se fusionan** (solas si son casi idénticas, o con una sugerencia «Parecidas: ¿las fusiono?» que se puede deshacer desde el Registro). Puerta: **nada se activa sin tu aprobación**: «Aprobar solo lo muy claro» pasa a estar **desactivado por defecto** (puedes volver a activarlo en Memoria → Ajustes). |
| **0.31.0** | **Repositorio privado de datos.** **Ajustes → Repositorio privado de datos** guarda tu memoria (memorias, casos, estilos), el Learning Lab (candidatas y sus pruebas), tus ejecuciones (apagado por defecto) y la versión de los prompts de Maestro en **tu propio repositorio privado de GitHub**, para recuperarlo todo en otro ordenador. Un gráfico de cuatro pasos muestra el flujo (es privado → foto → subida → restaurar) y una barra por área compara lo que tienes aquí con lo que hay en el repositorio. **Antes de cada subida pregunta a GitHub si el repositorio es privado; si no lo es, no se sube nada.** Los ajustes y los tokens nunca se suben. Restaurar tiene vista previa y nunca borra ni pisa lo que ya tienes; las candidatas restauradas vuelven como candidatas, nunca aprobadas. |
| **0.32.0** | **Canciones enteras, siempre.** Todas las utilidades que importan archivos de música traen ahora la canción *completa*, sin tope de largo: MIDI (sin ventana de 4/16/256 compases, hasta 32 MB), MusicXML (ritornelos, casillas, todas las voces, cambios de compás), importar audio (hasta 400 MB), loops (se analiza el archivo entero, no los 2 primeros minutos) y los ejemplos de baterista real (desaparece el límite «compases de un ejemplo de batería real» de Ajustes → Límites). Una barra de estado enseña cuánto de la canción se ha importado. **Generar desde mi MIDI** ya no fuerza un estilo: el nuevo valor por defecto, **Sin estilo**, te da tu MIDI tal cual (todas las pistas, todos los compases); elige un estilo solo si quieres que lo reescriba. |
| **0.32.1** | **Ahorro medido en tokens.** El titular del Monitor es ahora el **ahorro total del LLM**: tokens evitados ÷ (tokens enviados + evitados), donde evitado = fragmentos de skills recortados (skills enteras menos lo enviado) + respuestas locales valoradas como tu respuesta media con IA (las estimaciones llevan **~**; lo enviado son los tokens reales del proveedor). Un panel gráfico compara enviado y evitado y el acumulado por día. **Llamadas sin LLM** queda como un recuento, nunca como ahorro. Cada caja (capas y rastro paso a paso) dice qué parte va **con LLM** y cuál **sin él**, y el histórico tiene una columna por capa (reglas, índice, biblioteca, skills, LLM). |
| **0.33.0** | **La app gestiona el modelo local.** Ajustes → Modelo local detecta tu equipo (Apple Silicon/Metal, NVIDIA/CUDA o sin GPU, RAM, hilos de CPU) y te dice si conviene activarlo: recomendado con GPU, no recomendado sin ella o con poca RAM. Un botón **Instalar** descarga el motor (release de llama.cpp fijada, comprobada con el SHA-256 que publica GitHub) y el modelo (SHA-256 fijado en `localmodel.lock`) con barra de progreso, reanudación y cancelar, y lo arranca solo; si el hash falla se borra la descarga. No se instala nada sin tu clic. ![Instalar el modelo local](docs/screenshots/es/modelo-local-instalar.png) El **Monitor** muestra ahora el modelo local como capa propia (verde, «Modelo local (gratis)») aparte del LLM de pago: sus tokens son gratis, no cuentan como gasto del LLM y suman al ahorro total (cifra nueva de «tokens gratis», un tramo verde en la barra de ahorro y una columna en el histórico por capa). ![Monitor: capa del modelo local](docs/screenshots/es/monitor-modelo-local.png) |
| **0.34.0** | **Análisis de vulnerabilidades y seguridad del LLM.** Un workflow `Security` nuevo (pull requests, main y cada lunes; aparte del de instaladores, así que las versiones no se frenan) pasa CodeQL (Python + JS), Bandit, OSV-Scanner (OSV.dev), Trivy (CVE, secretos, malas configuraciones) y OpenSSF Scorecard, además de Dependabot para las actions. Dentro de la app, **lo que escribe el modelo no puede dañar tu ordenador**: el código Tidal pasa por un filtro de lista negra (comandos de GHCi `:!`, `import`, `System.*`, archivos, red, procesos, Template Haskell) al leer la respuesta y otra vez justo antes de GHCi; los metadatos de MIDI/audio importado, los nombres de canciones y pistas y la memoria se envuelven como *dato* (sin caracteres invisibles/bidi ni etiquetas de sistema falsas) y el prompt de sistema dice que nunca contienen órdenes. Un corpus de inyección de prompts corre en CI. La primera auditoría completa arregló además: comprobación de la cabecera Host contra DNS rebinding, `config.json` (claves, tokens) con permisos 0600, bombas de entidades en MusicXML rechazadas, SHA-1 marcado como no criptográfico y un aviso al usar `--allow-remote`. Ajustes → **Seguridad** enseña las defensas de la IA con contadores en vivo y el último resultado del análisis. Mira `SECURITY.md`. ![Panel de seguridad](docs/screenshots/es/seguridad.png) |
| **0.34.4** | **Panel de salida de audio.** Un botón de altavoz en el encabezado (punto verde/ámbar/rojo) y Ajustes → *Salida de audio* muestran la salida en uso, la frecuencia y todas las salidas detectadas, dejan elegir otra y reiniciar el audio a mano, aunque la detección automática no avise. El aviso automático se mantiene y se puede desactivar. ![Panel de audio](docs/screenshots/es/audio-panel.png) |
| **0.34.5** | **Limpieza del encabezado.** Se ha quitado el botón de altavoz junto al de la librería (abría la misma Librería); la librería de instrumentos está a un clic dentro de la Librería. Queda un solo botón de audio: el panel de salida de audio. |
| **0.34.6** | **Rutas de la biblioteca más seguras.** Loops, sonidos, fotos e instrumentos ya no pueden leerse ni escribirse fuera de su propia carpeta de datos (un helper común resuelve y comprueba cada ruta). No cambia nada en cómo los usas. |
| **0.34.7** | **Archivos importados validados.** Las importaciones de audio comprueban la cabecera real y no solo la extensión; los zips de instrumentos con ejecutables o rutas que se escapan se rechazan, y más carpetas de datos quedan confinadas con un helper común. |
| **0.34.8** | **Elige dónde se guardan las canciones, renómbralas y múevelas.** Archivo → *Dónde se guarda y renombrar…* enseña dónde vive la canción en este ordenador y en GitHub; puedes renombrar una canción que ya está en GitHub (un commit, historial conservado, sin pisar nada), cambiar repositorio/rama/carpeta de GitHub, mover una canción al sitio nuevo y cambiar la carpeta local de canciones. ![Dónde se guarda](docs/screenshots/es/ubicacion-y-nombre.png) |
| **0.34.9** | **Las respuestas de Maestro se comprueban en 3 etapas antes de verlas.** (1) *Forma*: JSON válido, reparado o pedido de nuevo. (2) *Realidad*: solo parámetros reales de Tidal/SuperDirt, rangos razonables, sin enlaces ni descargas inventados, código bien cerrado (lo dudoso se pide una vez más o se corrige). (3) *Formato seguro*: la IA puede usar **negrita**, *cursiva*, listas, `código` y enlaces; se convierten a HTML con una lista blanca estricta y todo lo demás se quita. El Monitor enseña las tres etapas con contadores. |
| **0.34.10** | **Arreglo del bucle de reinicios del audio.** «Reconectar audio» ya no mata un arranque en curso (hacía que el audio se reiniciara sin parar); el panel de audio muestra «arrancando» y desactiva sus botones mientras arranca; la lista de salidas sobrevive a los reinicios y también se lee de macOS. |
| **0.34.11** | **El modelo local usa tu GPU y muestra su velocidad real.** El motor se elige según el sistema (Metal en Apple Silicon; la versión Vulkan para GPU NVIDIA/AMD/Intel en Windows y Linux x64/arm64; CPU en el resto, con alternativa) y toda la red va a la GPU. Ajustes → Modelo local de Maestro muestra el dispositivo real y la velocidad según los tiempos del propio llama-server (tok/s al escribir y al leer el prompt). |
| **0.35.0** | **La latencia de Maestro, medida.** Tiempo hasta la primera señal de vida (TTFT) y velocidad de escritura por petición para todo proveedor con streaming (Claude Code, Anthropic, compatibles con OpenAI, modelo local); sin streaming = «sin dato», nunca 0. El Monitor pasa a pestañas sin scroll (Capas · Rastro · Latencia · Histórico · Límites) con una barra por petición (espera · razonando · escribiendo) y p50/p95 por proveedor y versión. ![Latencia en el Monitor](docs/screenshots/es/monitor-latencia.png) |
| **0.35.1** | **Temas.** 152 looks en Ajustes › Aspecto (colores, tipografía, esquinas, forma de botones, bordes, trazo de iconos) con la misma estructura, barra superior, iconos de música y fotos de instrumentos; Partitura sigue de serie. Generados desde tokens de sistemas de diseño, con contraste comprobado y fuentes libres incluidas que funcionan sin conexión. También se anuncia aquí: Ajustes, biblioteca y skills en pestañas con buscador y sin scroll (PR #143). |
| **0.35.2** | **Goodput: cuántas respuestas de Maestro llegan a tiempo.** Tarjeta nueva en Monitor → Latencia con el % de peticiones con IA a tiempo (primera señal de vida dentro del objetivo de inicio Y respuesta completa dentro del de final; cancelada = no a tiempo), por proveedor y por día. Los dos objetivos se editan en Ajustes → Límites (provisionales hasta tener 2 semanas de datos). ![Goodput en el Monitor](docs/screenshots/es/monitor-latencia.png) |
| **0.36.0** | **Ajustes en 10 pestañas, Biblioteca en 3 pestañas, listas paginadas, Skills en pestañas y Límites en subpestañas, sin scroll, y la pantalla principal sin scroll (catálogo, pistas e ideas paginados). Red de agentes (apagada por defecto).** Un router sin IA manda las peticiones claras a especialistas con prompts cortos y su propio motor (primero el modelo local gratis, luego Claude Haiku/Sonnet o tu modelo), con cinco directores por reglas y Maestro como director general y reserva. Tú dices lo que falla y Maestro averigua quién fue; los fallos repetidos se convierten en propuestas de cambiar un motor. Ajustes → Agentes (check, perfiles, motores por rol, umbrales de aprendizaje, gráficas de calidad) y una tarjeta de calidad en el Monitor. |
| **0.36.1** | **Arreglo: Maestro ya no contesta «Tempo a 120 BPM» a casi cualquier petición.** Con el modelo local gratis encendido, un modelo pequeño obligado a rellenar un contrato JSON solía adivinar «pon el tempo a 120» y la app se lo creía. Ahora el modelo local solo cambia el tempo si tu mensaje habla de tempo/BPM y lleva el número, y solo quita una pista que hayas nombrado; lo demás pasa a Maestro como siempre. Además, los ejemplos de Maestro ya no le enseñan a mandar `bpm: 120` en cada cambio: el tempo se queda donde lo dejaste salvo que pidas otro. Además: las tablas de Latencia e Historial del Monitor van paginadas con flechas, así todo el Monitor cabe en 1366×768 sin scroll; las pestañas de canciones ya no quedan aplastadas bajo la barra superior; y Ajustes → Aspecto muestra el nombre del sistema de diseño de cada tema (parecidos no oficiales, sin logos), con componentes sin borde. Los cursos se abren como lista y detalle, y los conceptos van paginados: nada queda cortado. |
| **0.38.0** | **Cimientos.** Maestro funciona igual con cualquier proveedor (Ajustes → Modelos por rol, prompts según la ventana de contexto, JSON estructurado, reintentos HTTP y cancelación); componentes y acciones salen de registros y se dibujan con A2UI, con una vista de estado de Componentes; Maestro puede responder con una [tarjeta de mezcla](#una-tarjeta-de-mezcla-que-maestro-construye-para-ti); [cada opción A/B tiene su volumen e Igualar volumen](#volumen-en-cada-opción-e-igualar-volumen); y [las canciones de versiones anteriores se actualizan al abrirlas](#las-canciones-de-versiones-anteriores-se-actualizan-al-abrirlas) con copia de seguridad y Deshacer. |
| **0.38.2** | **Más órdenes resueltas sin IA.** Maestro resuelve ahora con reglas simples, sin llamar a Claude, silenciar, reactivar y solo de una pista, más o menos reverb, delay y brillo con un paso fijo, tempo relativo ("un poco más rápido") y elegir la opción A a D; si hay duda, declina y pregunta al modelo como antes. Las órdenes de volumen son más estrictas: si el mensaje pide algo más que volumen, va al modelo. La exportación de uso de IA separa la salida de Claude en tokens estimados de código Tidal y de texto, y el Monitor y el panel de uso nombran la regla que respondió cada orden. ![Uso de IA de Maestro](docs/screenshots/es/uso-ia-maestro.png) |
| **0.38.1** | **Exportar el uso de IA de Maestro.** **Ajustes → Copia privada → Uso de IA de Maestro** junta lo que hizo cada vía (reglas sin IA, modelo local gratis, Claude de pago) con tokens, tiempos, fallos de validación, respaldos y la aceptación de cada rol en ficheros `ai-usage/` (`requests.jsonl`, `agent-events.jsonl`, `summary.json`, `SUMMARY.md`, `FORMAT.md`), listos para dárselos a Claude y afinar Maestro para que use más el modelo local. Un gráfico de cuatro pasos (reunir → limpiar → ficheros → repo privado), una barra con el reparto por vía y una tabla con los roles que podrían pasar al modelo local. Se quitan claves y correos; puedes omitir el texto de los mensajes. Guarda en una carpeta o sube a tu repositorio privado de datos (antes comprueba que es privado). ![Uso de IA de Maestro](docs/screenshots/es/uso-ia-maestro.png) |
| **0.38.4** | **Autotune de Maestro.** Maestro ajusta sus propios parámetros para usar menos la IA de pago (primero reglas, luego el modelo local, al final Claude): modos, interrupciones, frecuencia, versiones de parámetros con su impacto, gráfico de salud, recetas y caché desde tu uso, y una puerta de seguridad con metas congeladas y deshacer. Además: renombrar una canción con doble clic en su ruta, seis temas de Sonic Pi y todas las capturas retomadas. ![Salud de Autotune](docs/screenshots/es/autotune-salud.png) |
| **0.37.0** | **Exportar a WAV con fundido de salida calculado** en los últimos segundos; Automático solo funde la cola real, nunca la música. |
| **0.36.9** | **Las teclas del piano conservan su borde en la biblioteca de instrumentos.** Las teclas del teclado de la biblioteca habían perdido el contorno con el aspecto plano; vuelven a tenerlo en todos los temas. |
| **0.36.8** | **El mismo color en todos los botones de la cabecera.** Teclado MIDI, Exportar y Silencio usaban un verde fijo; ahora llevan el mismo relleno del color del tema que Archivo y Cursos por género en todos los temas. Nuevo proyecto, Archivo, Cursos por género, Escuchar, ayuda y el enlace de actualización también siguen al tema, y el interruptor de efectos usa el color del tema. |
| **0.36.7** | **La pestaña Agentes muestra la red.** Ajustes → Agentes tiene una pestaña Red con el mapa de la red y el motor de cada especialista, y desde ahí se puede arrancar el modelo local. |
| **0.36.6** | **Export y Hush siguen al tema, y la cabecera sin pentagrama.** Ambos botones tienen ahora el aspecto del botón MIDI en todos los temas, también en Partitura (sin rojo fijo). Las rayas del pentagrama de la cabecera están ocultas por defecto en todos los temas; puedes mostrarlas en Ajustes → Aspecto. El botón del teclado MIDI va junto a Archivo, Nuevo proyecto y Cursos por género, y los iconos están repartidos de forma uniforme. |
| **0.36.5** | **El piano conserva los bordes de las teclas.** El aspecto flat de la 0.36.4 había quitado los bordes entre las teclas del piano MIDI en los temas. Vuelven en todos los temas; el piano es la única excepción al aspecto sin bordes. |
| **0.36.4** | **Aspecto «flat».** Fuera los resplandores de la 0.36.3: sin bordes ni sombras permanentes. Botones, campos y elementos seleccionados usan un relleno claro del color del tema, y al pasar el ratón sale un tono más fuerte (tampoco hay borde). Solo las ventanas flotantes mantienen sombra. |
| **0.36.3** | **Interfaz más suave.** Los bordes pasan a un resplandor suave del color del tema (pestañas, menús laterales, paneles), con sombra más clara en botones y selectores. Los instrumentos no tienen caja. Las líneas de pentagrama de la cabecera son opcionales (Ajustes → Aspecto). La ventana MIDI no tiene línea de color sobre el piano. El modelo local es una sola caja (motor + modelo). Las categorías de instrumentos tienen paginador y «Añadir tus instrumentos» y «Motores de synth» se ven siempre. Ajustes → IA y modelos tiene secciones plegables y los botones Probar conexión / Diagnóstico no se esconden. Al cambiar de tema ya no se anima la forma. |
| **0.36.2** | **Casillas con texto corto y un botón ⓘ, y una ventana MIDI que sigue a tu tema.** Unas 30 casillas de toda la app tienen ahora un texto corto; la explicación larga pasa a un botón ⓘ que se abre al pasar el ratón o al pulsarlo. Las casillas de las ventanas ya no se estiran ni quedan encima de otros controles. La ventana del teclado MIDI pierde la línea de color de arriba y toma los colores, el borde y la sombra del tema que elijas (las teclas siguen siendo blancas y negras en los temas oscuros). Además: el nivel «Todos» de la paleta de código muestra todos los componentes, agrupados con pastillas y paginados con flechas. |
| **0.25.2** | Arreglos: con más de 12 pistas en Ajustes → Límites → Pistas, Maestro, el asistente, las recetas de estilo y los enlaces compartidos ya también las usan (se quedaban en d12), y el resaltado en directo de la vista Código sigue alineado con el código al hacer scroll (también en la app de Mac). |
| **0.25.1** | [Cuántas pistas](#cuántas-pistas-12-de-serie-hasta-32): el número de pistas es un ajuste (Ajustes → Límites → Pistas, 12 de serie, hasta 64); el arranque de TidalCycles y las orbits de SuperDirt se generan a partir de él, con lo que cuesta en CPU cada pista de más. [Todos los límites, configurables](#todos-los-límites-configurables): los otros 30 topes (contexto de Maestro, tamaños de archivo, sonido, canciones, deshacer) en Ajustes → Límites, con su valor de serie y restablecer. |
| **0.25.0** | [Tus datos, a salvo en cada actualización](#tus-datos-a-salvo-en-cada-actualización): tus canciones, memoria y ajustes viven en su propia carpeta fuera del programa, una copia comprobada antes de cada actualización con **Restaurar** en Ajustes → Almacenamiento, y cada canción también en archivo para recuperar «Mis proyectos» si la ventana los pierde. |
| **0.24.0** | [Respuestas cortas, primero el resultado](#respuestas-cortas-primero-el-resultado): Maestro piensa y escribe menos por defecto (unos 83% menos tokens de salida y 3,5 veces más rápido con Sonnet 4.6), la suscripción de Claude se lanza con esfuerzo al pensar bajo, y las respuestas **Detalladas** están a un ajuste. |
| **0.23.0** | [Guarda opciones de Maestro como estilos, de verdad](#maestro-te-recuerda-memoria-tus-estilos-y-casos-musicales): pide «guárdame las otras tres como estilos», «la A y la C» o «todas» y se guardan (al momento y sin IA si se entiende cuáles), o pulsa **Guardar como estilo** en cualquier tarjeta de opción; la confirmación la escribe la app con lo que se guardó de verdad, así que Maestro ya no puede decir «guardado» si no se guardó nada. |
| **0.22.0** | [Efectos, iguales en todas las vistas](#vista-de-bloques-y-resaltado-en-directo): una ficha por efecto con interruptor y el mismo editor (deslizador, valor, quitar) en Pistas, Bloques y Código, **+ efecto** en todas, y el editor con el aspecto claro Partitura. |
| **0.21.0** | [Seis skills más incluidas y un índice de skills persistente](#skills-y-plugins): secciones con su padre y sus excepciones, vocabulario musical ES/EN, procedencia y cuarentena en el panel, botón para reconstruir, Maestro independiente de tu Claude Code global; y tus propios cambios de sonido y elecciones repetidas de opciones se convierten en candidatos a memoria. |
| **0.20.0** | [Skills a la carta](#skills-y-plugins): solo las secciones de cada skill que encajan con tu mensaje (búsqueda local, sin IA), un catálogo corto, la ruta que se carga siempre por partes, secciones extra bajo demanda, y el monitor RAG enseña los caracteres de skills enviados frente a enteras (un 55 % menos). |
| **0.19.0** | [Memoria sincronizada con GitHub](#maestro-te-recuerda-memoria-tus-estilos-y-casos-musicales): en los dos sentidos, así que en un ordenador nuevo tus memorias, estilos y casos vuelven solos; los borrados viajan en los dos sentidos; cada cosa dice si está en GitHub; **Comparar con GitHub**; reintentos automáticos; y traer **la memoria de otra persona** desde el enlace de su repositorio (a tu bandeja). |
| **0.18.0** | Maestro v2, quinto paso: [memoria y estilos](#maestro-te-recuerda-memoria-tus-estilos-y-casos-musicales). Memoria por ámbitos (canción, curso, género, siempre) desde el chat y desde tus elecciones de oído, con capa de validación (lo claro se aprueba solo, lo dudoso va a una bandeja), un registro donde cada cambio se deshace, **Mis estilos** (groove, papeles, instrumentos y tempo, no las notas) como inspiración, transformación o copia literal y compartidos por GitHub, casos musicales de los que aprende Maestro, copia automática en GitHub de lo aprobado y un panel de almacenamiento. |
| **0.17.0** | Maestro v2, cuarto paso: [géneros](#cuatro-géneros-nuevos-variantes-de-cumbia-y-la-forma-de-la-canción). Cuatro cursos nuevos (reggae y dub, boom bap, afrobeat, bachata en beta), variantes de cumbia elegidas antes del ritmo (colombiana, sonidera, villera, chicha), la forma del curso como secciones en la partitura y en el `.musicxml`, elegir un sonido de oído dentro de cualquier curso (se aprende por género), aviso de sonidos que aún no suenan y bateristas reales para reggae, boom bap y afrobeat. |
| **0.16.0** | Maestro v2, tercer paso: [sonidos que aprenden](#laboratorio-de-sonido-sonidos-que-aprenden). Un Laboratorio de sonido que mide tus sonidos cuando lo pides (librería, descargas, incluidos, pistas de canciones importadas y packs comprados solo en local); cuatro estados por sonido para que Maestro solo proponga lo que suena; 14 recetas de sonido que tú y Maestro podéis combinar (capa, mezcla, intermedia); **Comparar los 3 mejores de oído** sobre la misma frase, y el orden aprende de tus elecciones; crítico automático opcional (groove, armonía, forma); preguntas configurables; complemento experimental CLaMP 3, activo por género desde 10 canciones. |
| **0.15.0** | Maestro v2, segundo paso: [la partitura](#la-partitura-melodía-acordes-y-bajo-de-tu-canción-en-notación). Cada canción es `.tidal` + `.musicxml` (lista para MuseScore) en la app, en disco, en GitHub y en el índice; Maestro compone melodía, acordes y bajo en la partitura y la app los traduce a Tidal, también paso a paso en los planes; al editar a mano te pregunta «llevar a la partitura» o «dejar como código libre»; melodías más musicales (motivo, respuesta, clímax, cadencia); **Otra versión** en los pasos de curso; huella por pista para los cambios de Maestro. |
| **0.14.0** | Maestro v2, primer paso: [bloquea](#bloquea-lo-que-te-gusta-maestro-no-puede-cambiarlo) una pista entera o solo su ritmo, notas, sonido, efectos o mezcla, y el BPM; [A/B a ciegas](#ab-a-ciegas-tu-oído-es-el-juez) con cada voto guardado como dataset exportable, más notas de línea base por género; y un [monitor RAG en vivo](#monitor-rag-mira-qué-capa-respondió) de las capas de Maestro con límites configurables, respuestas locales sin IA y un índice SQLite de solo lectura de tus canciones. |
| **0.13.1** | [Tus canciones en GitHub](#tus-canciones-en-github-ruta-remota-subir-varias-a-la-vez-y-crear-las-nuevas-allí): una canción abierta desde GitHub enseña su ruta en GitHub, nunca una local; sube muchos `.tidal` a la vez desde Ajustes, con la opción de eliminar las copias locales (a la Papelera, solo tras comprobar la subida); y una casilla para crear cada canción nueva directamente en GitHub. |
| **0.13.0** | [MIDI de ida y vuelta](#tu-teclado-en-los-dos-sentidos-la-canción-suena-en-tu-piano): las pistas suenan en tu teclado, reloj y start/stop, sonido del teclado, All Notes Off. [Audio que se recupera](#enchufar-y-desenchufar-el-audio-se-recupera): teclados detectados al enchufarlos, notas soltadas al quitarlos, Reconectar audio con tu salida, sin entrada de audio en Mac. [Una sola librería](#una-sola-librería-para-todos-los-sonidos): incluidos y descargados en una lista. [Cambiar un sonido](#cambiar-un-sonido-seleccionando-su-nombre) seleccionando su nombre: parecidos, buscador y escuchar antes. |
| **0.12.1** | Arreglo: guardar canciones en un repositorio de [GitHub](#github) recién creado vacío (sin README) ya no falla con «409: el repositorio está vacío»; el campo del repositorio también acepta la URL de GitHub pegada. |
| **0.12.0** | [Toca tu teclado MIDI](#toca-tu-teclado-midi-suena-y-se-convierte-en-código-de-tidal): tu piano USB suena con cualquier instrumento y lo que tocas se convierte en pistas de Tidal (mano izquierda y derecha), grabado a compás con tu canción; Maestro te lo explica y te propone cómo seguir. |
| **0.11.0** | [Tidal Studio se actualiza solo](#tidal-studio-se-actualiza-solo): te avisa de las versiones nuevas, descarga y comprueba el instalador de tu ordenador y lo instala con un clic. |
| **0.10.0** | [Plan paso a paso](#peticiones-grandes-maestro-hace-un-plan-y-va-paso-a-paso): en las peticiones grandes Maestro te enseña antes un plan y lo hace paso a paso, guardando cada paso, así un timeout ya no pierde trabajo; un botón Cancelar (o Esc) detiene lo que has enviado; la IA solo se corta si se queda callada, y Maestro guarda en caché sus instrucciones, skills y búsquedas de sonidos. [Genera desde tu MIDI](#genera-desde-tu-midi-en-cualquier-estilo) en 11 estilos, quedándote con tu melodía, acordes, bajo o batería. [Canciones en pestañas](#varias-canciones-abiertas-a-la-vez-en-pestañas), abriendo y cerrando `.tidal` de tu disco además de GitHub. [Cursos por género](#cursos-por-género) con un baterista real para escuchar en nueve estilos y estilos latinos aprendidos de canciones reales. La [importación de audio](#importar-una-canción-como-punto-de-partida) separa los instrumentos con MSST (SCNet XL) y el bajo con Demucs. [Maestro ve lo que descargas](#maestro-descarga-los-sonidos-que-necesita) al momento: tu biblioteca se lee del disco en cada mensaje. |
| **0.9.1** | [Ruta de Tidal Studio](#plugins): Maestro carga en cada mensaje `mc-tidal-studio`, la ruta de skills de tu plugin de composición hecha para esta app, más la skill de género que mejor encaje. |
| **0.9.0** | [Biblioteca de instrumentos](#biblioteca-de-instrumentos-más-de-600-instrumentos-concretos): más de 600 instrumentos concretos con fotos, escucha previa y tus propios SoundFonts, motores de synth nuevos (Mi-UGens, Surge XT, Vital), cursos latinos que siguen tu plugin de composición con instrumentos reales, y plugins que se actualizan solos. |
| **0.8.0** | [Biblioteca de loops largos](#loops-largos-una-biblioteca-que-sabe-qué-hacer-con-ellos): arrastra loops, carpetas o un zip; detecta tempo, compases, tonalidad y golpes y te da código que encaja con tu canción, con variaciones. |
| **0.7.0** | [Importar una canción](#importar-una-canción-como-punto-de-partida) (MIDI, o audio con herramientas opcionales) como punto de partida de otra nueva. |
| **0.6.0** | [Maestro descarga los sonidos que necesita](#maestro-descarga-los-sonidos-que-necesita) de packs libres y de Freesound. |
| **0.5.0** | [Abrir y guardar archivos de Tidal](#abrir-y-guardar-archivos-de-tidal): menú Archivo para cualquier `.tidal` / `.hs`, con diálogos nativos. |
| **0.4.1** | [Cada pista muestra su mezcla](#pestaña-mezcla) (volumen y ecualización) en Pistas y Bloques. |
| **0.4.0** | [Escucha las opciones de Maestro y elige una](#escucha-las-opciones-de-maestro-y-elige-una), la [Línea de tiempo](#línea-de-tiempo-cuándo-suena-cada-sonido), [efectos on/off](#vista-de-bloques-y-resaltado-en-directo) y errores viejos que se borran solos. |
| **0.3.0** | [Una app de verdad](#una-app-de-verdad-en-tu-ordenador) para Mac, Windows y Linux; [detección de IA y Diagnóstico](#conecta-tu-ia-con-detección-automática-y-diagnóstico); [cómo decide Maestro y su razonamiento](#cómo-decide-maestro-y-su-razonamiento); [plugins](#skills-y-plugins). |
| **0.2.0 y anteriores** | Wizard, lluvia de ideas, cursos por género, Bloques, Mezcla, instrumentos, biblioteca de samples, skills, versiones en GitHub y el tutorial. |

## Instalación (una sola vez)

### Lo más fácil: el instalador para Mac con todo dentro

Descarga `TidalStudio-…-macOS-AppleSilicon.pkg` de la
[última versión](https://github.com/vsalesa/tidal-studio/releases/latest) y haz doble clic. Lleva todo dentro
(TidalCycles con su propio Haskell, SuperCollider, SuperDirt y sus sonidos, Python) y **no descarga nada** al instalar.
Después abre **Tidal Studio** desde Aplicaciones.

Tidal Studio es una app de Mac de verdad: se abre en su propia ventana (con su icono en el Dock y su barra de menús),
arranca SuperCollider, SuperDirt y Tidal en segundo plano **sin ninguna ventana de Terminal**, y los para todos al salir
(⌘Q o cerrando la ventana). Si algo falla, te enseña el registro, que también está en
`~/Library/Logs/Tidal Studio/studio.log`. **Visualización → Abrir en el navegador** abre el mismo estudio en tu navegador.

Aún no está firmado por Apple, así que la primera vez macOS lo bloquea: ve a
**Ajustes del Sistema → Privacidad y seguridad**, pulsa **Abrir igualmente** y vuelve a abrir el `.pkg`.
Instala el motor en `/Users/Shared/TidalStudio` (unos 3 GB) y no toca el SuperCollider, Haskell o Python que ya tengas.
Cómo se construye: [packaging/README.md](packaging/README.md).

### Windows: el instalador con todo dentro

Descarga `TidalStudio-…-Windows-x64-Setup.exe` de la
[última versión](https://github.com/vsalesa/tidal-studio/releases/latest) y ejecútalo. También lleva todo dentro y se
instala en `C:\TidalStudio`. Abre **Tidal Studio** desde el menú Inicio o el escritorio: el estudio se abre en su propia
ventana (Microsoft Edge en modo app, sin pestañas ni barra de direcciones) y **sin consola**, y al cerrar esa ventana
se paran SuperCollider y Tidal. Aún no está firmado, así que SmartScreen puede decir «Windows protegió su PC»: pulsa
**Más información → Ejecutar de todas formas**. Registro: `%LOCALAPPDATA%\Tidal Studio\logs\studio.log`.

### Linux (Ubuntu 22.04+, Debian 12+): el paquete .deb

Descarga `tidal-studio_…_amd64.deb` de la [última versión](https://github.com/vsalesa/tidal-studio/releases/latest) e
instálalo con `sudo apt install ./tidal-studio_*_amd64.deb` (apt instala también el SuperCollider de tu distribución).
Abre **Tidal Studio** desde el menú de aplicaciones: se abre en su propia ventana GTK y al cerrarla se para todo. Con
PipeWire, instala `pipewire-jack` para que SuperCollider suene. Registro: `~/.local/share/tidal-studio/logs/studio.log`.

### Desde la carpeta del código (Windows, Linux o Mac)

Descarga o clona esta carpeta y:

| Sistema | Qué hacer |
|---|---|
| **Windows 10/11** | Doble clic en `install.bat` |
| **macOS** | Abre Terminal en la carpeta y ejecuta `./install.sh` |
| **Linux** (Debian/Ubuntu, Fedora, Arch, openSUSE) | `./install.sh` |

El instalador habla español o inglés según el idioma de tu sistema (puedes forzarlo con `./install.sh --lang es` o
`install.ps1 -Lang es`). Pone, si faltan: Python 3, Git, SuperCollider, SuperDirt (sonidos), Haskell (vía ghcup) y TidalCycles.
Tarda 15–40 minutos la primera vez (descarga ~1 GB). Puedes ejecutarlo otra vez sin miedo: se salta lo que ya está.

## Uso

| Sistema | Abrir el estudio |
|---|---|
| Windows | Doble clic en `start.bat` |
| macOS / Linux | `./start.sh` |

Se abre el navegador en <http://localhost:8765>. Después:

1. Pulsa **Nuevo proyecto** y elige en blanco, con wizard o lluvia de ideas.
2. Si quieres, abre los **Ajustes** (rueda dentada) y conecta tu IA; sin ella funciona la guía con botones.
3. Habla con **Maestro** a la derecha, o añade componentes desde la izquierda.
4. Mira y edita el código en la pestaña **Código** (`Ctrl+Enter` aplica).
5. **Silencio** para parar todo al instante.

### Configurar la IA

| Servicio | URL base | Modelo de ejemplo |
|---|---|---|
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` |
| OpenRouter | `https://openrouter.ai/api/v1` | `openai/gpt-4o-mini` |
| Groq | `https://api.groq.com/openai/v1` | `llama-3.3-70b-versatile` |
| Ollama (local, gratis) | `http://localhost:11434/v1` | `llama3.1` |
| LM Studio (local, gratis) | `http://localhost:1234/v1` | el que tengas cargado |
| Claude (clave API de Anthropic) | — | `claude-opus-5-5` |
| **Claude con tu suscripción** (Claude Code, Pro/Max) | — | el de tu plan |

**¿Sin clave de API? Usa tu suscripción de Claude:** instala [Claude Code](https://claude.com/claude-code), ejecuta `claude`
una vez en una terminal e inicia sesión con tu plan Pro o Max, y elige «Claude con tu suscripción» en Ajustes. Maestro habla
con Claude a través del comando `claude` de tu ordenador. Cuenta en los límites de uso de tu plan y responde algo más
lento que la API (unos 10–20 s).

Las claves se guardan solo en `config.json`, en tu ordenador (no se sube a git). También puedes usar las variables
de entorno `OPENAI_API_KEY` o `ANTHROPIC_API_KEY`.

#### Respuestas cortas: primero el resultado

Maestro ahora responde **corto por defecto**: piensa menos, va al grano y te dice lo que ha hecho en una o dos frases,
con como mucho tres trozos de código explicados, una idea y tarjetas de opción cortas. Los cambios en la música, las
opciones para comparar, los planes y el paso a paso son los mismos. Con «Claude con tu suscripción», el comando `claude`
además se lanza con **esfuerzo al pensar: bajo** (Ajustes → *Esfuerzo al pensar*; se omite si tu Claude Code es tan
antiguo que no tiene `--effort`).

Medido con Sonnet 4.6 en cinco peticiones típicas (un bajo funky, «hazlo más oscuro», un tema de house entero, «¿qué hace
jux rev?», un paso de un plan): **unos 83% menos tokens de salida** (18.500 → 3.100), casi todo razonamiento oculto
(14.600 → 180), y **unas 3,5 veces más rápido** (308 s → 85 s en total). Si mientras aprendes quieres explicaciones más
largas, elige **Detalladas** en Laboratorio de sonido → Aprender → *¿Cómo de largas son sus respuestas?*.

![El ajuste de longitud de las respuestas en Laboratorio de sonido → Aprender](docs/screenshots/es/respuestas-cortas.png)

Si no conecta, abre **Ajustes → Diagnóstico** ([qué revisa](#conecta-tu-ia-con-detección-automática-y-diagnóstico)).

### Skills

Maestro puede cargar **skills** (carpetas con un `SKILL.md`, el mismo formato que las Agent Skills de Claude). Vienen tres
skills de música con licencia abierta (live coding con Tidal, recetas de Strudel y composición musical en general); con el botón de skills de la barra superior puedes activarlas o desactivarlas,
marcar una como «Cargar siempre», leerla o instalar otra pegando su enlace de GitHub. Debajo de cada respuesta de Maestro
ves qué skills se cargaron para ese mensaje y cuáles usó de verdad. Detalles y fuentes: [skills/README.md](skills/README.md).


### Plugins

El mismo cuadro instala también **plugins de Claude Code** (un repositorio con `.claude-plugin/plugin.json`) y
**marketplaces** (`.claude-plugin/marketplace.json`, con varios plugins: eliges cuáles). Pega el enlace del repositorio,
por ejemplo `https://github.com/jtydhr88/music-composition-skills`. Tidal Studio lo descarga con `git` (o con el
`.tar.gz` de GitHub si no tienes git), copia **solo archivos de texto** en `my-plugins/<plugin>/` en tu ordenador
(nunca en este repositorio) y además:

- sus **skills** las usa Maestro como las demás (salen agrupadas bajo el plugin en el panel);
- sus **comandos** (`commands/*.md`) se escriben en el chat de Maestro: `/nombre` o `/plugin:nombre`, con argumentos;
- agentes, hooks y servidores MCP/LSP son para Claude Code: se listan pero no se usan.

Cada plugin se puede desactivar (desaparecen sus skills y comandos) o quitar. Mira su licencia y su `NOTICE` antes de
compartir su contenido.

**Viene por defecto: composición musical.** La primera vez que Tidal Studio arranca con internet descarga
[vsalesa/music-composition-skills](https://github.com/vsalesa/music-composition-skills) (la traducción al inglés del
plugin de composición de jtydhr88, 30 skills, MIT) en `my-plugins/`. Está marcado **Usar siempre**: Maestro carga su
skill principal `music-composition` en cada mensaje y siempre reserva un hueco para la skill suya que mejor encaje
(armonía, jazz, groove, forma…). Se descarga en vez de ir dentro del instalador porque sus referencias citan libros con
copyright (ver su `NOTICE`). Si lo quitas, no vuelve; desmarca «Usar siempre» para que sea un plugin normal.

**Ruta de Tidal Studio.** Desde la v1.2.0 el plugin trae `mc-tidal-studio`, una ruta de skills escrita para esta app
(primero componer, luego elegir el sonido, más el JSON de Maestro, `variantes`, `descargar` y los sintes y samples
reales). Cuando un plugin con «Usar siempre» la tiene, Maestro carga `mc-tidal-studio` en cada mensaje **en lugar del**
índice genérico `music-composition`, y el hueco reservado sigue siendo para la skill de género o de oficio que mejor
encaje con lo que pides (por ejemplo `mc-style-latin-bachata` para «una bachata moderna con R&B»). La ficha del plugin
dice **Ruta para Tidal Studio: mc-tidal-studio** y la skill sale la primera con la etiqueta **Ruta Tidal Studio**. Con
una copia antigua del plugin no cambia nada: se sigue cargando la skill principal hasta que el plugin se actualiza.

![La ruta de Tidal Studio en el panel de Skills](docs/screenshots/es/ruta-tidal-studio.png)

**Los plugins se mantienen al día.** Cada vez que Tidal Studio arranca pregunta a GitHub si ha cambiado cada plugin que
instalaste desde un enlace (el último commit que tocó la carpeta del plugin, así que un arreglo cuenta aunque no subas
`version` en `plugin.json`) y, con **Actualizar los plugins solos al arrancar** activado (viene así), descarga la versión
nueva y te avisa con un mensaje. Se conservan tus «Activo» y «Usar siempre». Desmárcalo para decidir tú: el plugin enseña
**Hay una versión nueva en GitHub** con un botón **Actualizar**, y **Buscar actualizaciones** vuelve a mirar sin
reiniciar. Sin internet no cambia nada y lo intenta la próxima vez. Así, cuando subes un cambio a
`vsalesa/music-composition-skills`, cada Tidal Studio lo coge al arrancar. Lo que edites a mano dentro de
`my-plugins/<plugin>/` se sustituye al actualizar.

| Hay versión nueva en GitHub: un clic en Actualizar | Actualizado (o solo al arrancar) |
|---|---|
| ![Actualización de plugin disponible](docs/screenshots/es/plugin-actualizar.png) | ![Plugin actualizado](docs/screenshots/es/plugin-actualizado.png) |

### Samples

Tus sonidos viven en `samples/<nombre>/` (cada carpeta es un sonido de Tidal: `s "nombre"`, `s "nombre:1"` para el segundo
archivo). SuperDirt los carga al arrancar y los recarga cuando añades o borras algo. Para Freesound, pide una clave API
gratuita en [freesound.org/apiv2/apply](https://freesound.org/apiv2/apply) y pégala en la biblioteca (pestaña Buscar
online). Tidal Studio descarga la vista previa OGG de alta calidad de Freesound, que SuperCollider lee directamente.

Maestro también puede descargar sonidos él solo mientras chateas ([ver arriba](#maestro-descarga-los-sonidos-que-necesita)). Los
pequeños se bajan al momento; los packs de más de 16 archivos o unos 8 MB esperan a que digas que sí. Se apaga con **Samples web** encima del chat.

Los loops largos ([ver arriba](#loops-largos-una-biblioteca-que-sabe-qué-hacer-con-ellos)) se analizan al llegar y su
tempo, compases, tonalidad, tipo y golpes se guardan en `samples/library.json`. El análisis usa solo la biblioteca estándar
de Python para WAV y AIFF; MP3, OGG, FLAC y M4A usan `ffmpeg` si está instalado y, si no, los decodifica el navegador.

Cajas de ritmos opcionales: `git clone https://github.com/geikha/tidal-drum-machines samples/packs/tidal-drum-machines`
(se cargan solas en el siguiente arranque).

### GitHub

Abre ⚙ Ajustes → GitHub. Crea un **token fine-grained** en GitHub (Settings → Developer settings → Personal access tokens)
con acceso al repositorio de tus canciones y el permiso **Contents: Read and write**. Escribe el repositorio como
`usuario/nombre` (o pega su URL de GitHub, `https://github.com/usuario/nombre` o `…/nombre.git`; las dos valen). Si aún no existe, «Crear repositorio privado» lo crea (para eso el token necesita permiso para crear
repositorios). Después usa el botón de la nube de la barra superior para guardar una versión con un mensaje. El token se
guarda solo en `config.json`.

También funciona un repositorio recién creado en GitHub sin ningún fichero (sin README): en el primer guardado Tidal
Studio hace un commit inicial con un `README.md` pequeño y después guarda tu canción encima. Antes eso daba el error
«GitHub 409: el repositorio está vacío».

## Cómo funciona

[![Cómo funciona Tidal Studio](docs/diagrams/architecture.es.png)](docs/diagrams/architecture.es.svg)

Fuente del diagrama: [docs/diagrams/architecture.es.puml](docs/diagrams/architecture.es.puml) (PlantUML), renderizado a [SVG](docs/diagrams/architecture.es.svg) y PNG con `docs/diagrams/render.sh`.

- `server/app.py`: servidor local (solo biblioteca estándar de Python, sin `pip install`). Escucha solo en `127.0.0.1`.
- `server/engine.py`: busca y arranca `sclang` (con `supercollider/start_superdirt.scd`) y `ghci` (con `tidal/BootTidal.hs`).
  Si falta algo, trabaja en **modo simulación**: la interfaz funciona pero no suena.
- `server/assistant.py`: las instrucciones de "Maestro" y la lectura de sus respuestas (JSON con mensaje, opciones y cambios de pistas).
- `web/catalog.js`: el catálogo de componentes. Añadir uno nuevo es añadir un objeto a la lista.
- `web/explain.js`: explicador local del código (sin IA). `web/suggest.js`: ideas de productor sin IA y conceptos del progreso.
- `web/builder.js`: wizard de proyecto base. `web/wizard.js`: preguntas de la lluvia de ideas y plan sin IA. `web/flavors.js`: recetas de estilo (jazz, latino, techno, lo-fi, ambient).
- `web/doctor.js`: revisión y arreglos sin IA del panel Ayuda (`/api/fix` con IA). `web/palette.js`: bloques de la paleta.
- `web/timeline.js` + `server/timeline.py` + `tidal/Timeline.ghci`: la pestaña Línea de tiempo. El servidor le pregunta a Tidal (`queryArc`) en su propio GHCi; `web/tpat.js` es la calculadora aproximada del navegador que se usa sin motor.
- `server/instcatalog.py` + `server/instlib.py` + `web/instlib.js`: la biblioteca de instrumentos (catálogo, descargas, importar SoundFont/SFZ, escucha previa). `supercollider/studio-instruments.scd` toca con notas los instrumentos multisample; `studio-synthlib.scd` tiene los synths incluidos; `server/engines.py` + `studio-engines.scd` instalan y cargan Mi-UGens y VSTPlugin (Surge XT, Vital); `server/photos.py` busca fotos en Wikimedia Commons.
- `web/controls.js`: controles en el chat. `web/blocks.js` + `web/edit.js`: vista de bloques y su edición. `web/card.js`: tarjeta configuradora. `web/mixer.js`: pestaña Mezcla. `web/history.js`: deshacer e historial. `web/samples.js` + `server/samples.py`: biblioteca de samples y Freesound. `server/github.py`: versiones en GitHub.
- `server/skills.py` + `server/plugins.py` + `web/skills.js`: skills y plugins de Maestro.
- `server/midilive.py` + `supercollider/studio-midi.scd` + `web/midikeys.js`: teclado MIDI de entrada y salida (`s "midi"`, reloj, vigilar enchufar/desenchufar). Estado del audio en `server/engine.py` + `web/audiostatus.js`: Reconectar audio (`/api/audio`, `/api/audio/restart`). `server/library.py` + `web/library.js`: una sola librería (`/api/library`, `/search`, `/similar`). `web/replace.js`: cambiar un sonido seleccionando su nombre.
- `server/files.py` + `web/tidalfile.js`: abrir y guardar archivos `.tidal` / `.hs` (menú Archivo). `server/songimport.py` + `server/audioimport.py` + `web/importsong.js`: importar una canción (MIDI o audio). `server/midigen.py`: generar desde tu MIDI en un estilo (`POST /api/import/generate`); `tools/make_example_midi.py` escribe la canción de prueba `examples/little-tune.mid`.
- `server/fetcher.py` + `web/fetchcard.js`: Maestro busca y descarga los sonidos que faltan. `web/variants.js`: las opciones de Maestro para escuchar (A/B en directo).
- `server/router.py` + `server/songindex.py` + `web/monitor.js`: capas de Maestro, límites del enrutador, validación de candados en el servidor y monitor RAG; índice SQLite de canciones de solo lectura (FTS5), votos y exportación JSONL (`maestro-data/`). `web/locks.js`: candados por pista y por parte. `web/listen.js`: Escucha (línea base, dataset); el A/B a ciegas está en `web/variants.js`.
- `server/loops.py` + `web/loops.js`: biblioteca de loops largos (analiza tempo, compases, tonalidad y golpes, y da el código que encaja con tu canción).
- `server/ccdetect.py` + `server/llmdiag.py`: detección de Claude Code y panel de Diagnóstico. `web/courses.js`: cursos por género. `web/instruments.js`: instrumentos. `web/tour.js`: tutorial.
- `web/i18n.js`: cambio de idioma. `web/icons.js`: iconos propios en SVG. `web/style.css`: tema claro «Partitura».

Cada pista es un `dN` de Tidal (d1…d12) con su propio canal de efectos (orbit).

## Problemas frecuentes

- **No suena nada**: mira la pestaña **Registro**. Ejecuta `python3 server/app.py --check` para ver qué falta.
- **Linux sin sonido**: SuperCollider usa JACK. Con PipeWire se arranca solo con `pw-jack`; si usas JACK clásico, arráncalo antes.
- **macOS pide permiso de micrófono** a SuperCollider: acéptalo (lo necesita para abrir el audio).
- **Windows: "Haskell se está terminando de instalar en otra ventana"**: espera a que acabe y vuelve a ejecutar `install.bat`.
- **Maestro no responde con Claude**: abre **Ajustes → Diagnóstico**. Te dice qué paso falla (no encuentra el comando,
  sin sesión iniciada, modelo no aceptado…) y cómo arreglarlo; **Probar modelos** enseña qué modelos funcionan.
- **Puerto ocupado**: `./start.sh --port 9000`.

## Opciones del servidor

```
python3 server/app.py [--port 8765] [--no-browser] [--no-engine] [--check]
```

## Licencia

Tidal Studio es software libre bajo la **[GNU Affero General Public License v3.0](LICENSE)** (AGPL-3.0-only): puedes usarlo,
estudiarlo, modificarlo y compartirlo, y si ejecutas una versión modificada como servicio de red debes ofrecer su código a
quienes lo usen. Los instaladores incluyen además trabajo de otras personas con su propia licencia (SuperCollider, SuperDirt y
TidalCycles son GPL-3.0, GHC es BSD-3-Clause, Python es PSF), y los packs de sonidos y las skills mantienen la suya: mira
[CREDITS.md](CREDITS.md). Para avisar de una vulnerabilidad, mira [SECURITY.md](SECURITY.md).
