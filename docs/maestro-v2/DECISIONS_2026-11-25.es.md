# Maestro Core — decisiones de arquitectura (25-11-2026)

**Estado:** aprobadas por Victor el 25-11-2026, una a una. **Mandan:** donde [EXECUTION_STUDIO_LEARNING_V24.en.md](EXECUTION_STUDIO_LEARNING_V24.en.md) no coincida con este archivo, gana este archivo. Versión en inglés: [DECISIONS_2026-11-25.en.md](DECISIONS_2026-11-25.en.md).

El documento de arquitectura se escribió en varias iteraciones el mismo día y conservaba partes de las anteriores. La revisión encontró 13 contradicciones entre iteraciones y una capa que faltaba: la de guardar los datos del usuario. Aquí se anota cómo se resolvió cada una.

## 1. Las 13 decisiones

| # | Tema | Decisión |
|---|---|---|
| 1 | Papel del modelo local | El modelo local es la **capa oficial de comprensión** del Gateway, antes del Conductor, y devuelve la misma ficha de intención que Haiku. Se retira el "diferido hasta tener evidencia" de la 0.8. |
| 2 | Ficha de intención | **Una sola** ficha, la del Gateway: tipos de mensaje, varias peticiones por mensaje y las palabras que lo justifican. Sustituye a `IntentTask`/`RoutingResult` del `intent_resolver`. |
| 3 | Llamadas a Claude | **Gastar siempre lo mínimo.** Para entender se usan primero el parser, RAG/FTS5 y el modelo local, sin llamar a Claude. Haiku es **solo un respaldo** para cuando no hay modelo local ni respuesta del RAG. Después hay como mucho **1 llamada musical**; si la petición creativa ya está clara, 1 llamada en total. El modelo local no cuenta como llamada. Los ejemplos A, B y C deben mostrar el paso del Gateway. |
| 4 | Nombres | En el texto no se usa "agente", "worker" ni "especialista". Una **capacidad** es la unidad de nivel superior y puede ser totalmente determinista; un **perfil** es su parte generativa opcional. Los nombres de los esquemas pueden quedarse hasta que se revisen. |
| 5 | Carpetas del código | Una sola organización, que une la 0.13.2 (motor aprobado) con la 0.16.8 (NLU). Ver la sección 3. `nlu/` usa `knowledge/` y `providers/`. Se retiran las de la 0.12 y la Parte I §10. |
| 6 | Orden de trabajo | **Un solo plan**, de la 0.25 a la 0.31 (sección 6). |
| 7 | Comparación | Siempre contra **la última versión publicada** (hoy la 0.24.0). |
| 8 | Nombres de fase | Cada fase lleva **la versión de la app** en la que sale (0.25, 0.26…). Sin etiquetas V24.x. |
| 9 | Guardar prompts | Se guarda en local el texto completo enviado a Claude y su respuesta. **Es configurable y por defecto se borra lo que tenga más de 90 días.** Los datos básicos (tiempos, tokens, resultado) se guardan siempre. |
| 10 | Nombres de carpetas de datos | **Por lo que guardan, no por dónde están**, y con los mismos nombres en local (dentro de `data/`) y en GitHub. Ver la sección 4. |
| 11 | JSONL | Lo que ya está en JSONL sigue igual (la descarga de votos A/B). La regla de "solo JSON" vale para lo nuevo. |
| 12 | Instalación del modelo local | El modelo **viene instalado con la app** y se enciende o apaga con **un botón** en Ajustes. El instalador crece unos 0,5 a 1,5 GB (hoy el .pkg de Mac pesa unos 608 MB). |
| 13 | GitHub y privacidad | **Dos configuraciones de GitHub.** *Compartible* (puede ser pública): `songs/` y los estilos que decidas compartir. *Privada*: `memory/`, `executions/`, `learning/` y `prompts/`. Antes de subir, la app comprueba que el repo privado lo es; si no, no sube y avisa. Al configurarlo, ofrece copiar la memoria ya guardada en el repo actual y avisa de que las copias antiguas siguen en su historial. |

## 2. Capa nueva: tus datos a salvo (sale en la 0.25)

Hoy (0.24) la app instalada funciona desde una copia del programa en tu carpeta de usuario. `maestro-data/` (memoria, sonidos, índice de canciones e índice de conocimiento), `cache/` y `references/` viven **dentro de esa copia**. Sobreviven a las actualizaciones solo porque los instaladores no traen esas carpetas. Las canciones ("Mis proyectos") viven en el almacenamiento del navegador de la ventana, y no se hace ninguna copia antes de migrar una base de datos.

Qué hay que hacer:

- Una carpeta `data/` **al lado** de la copia del programa, no dentro, con una migración única de lo que ya existe.
- Una **copia antes de cada actualización** y **antes de cada migración**, guardando las 5 últimas en `data/backups/`, con un botón **Restaurar** en Ajustes → Almacenamiento.
- **Canciones guardadas en archivo** en `data/songs/<nombre>/`, con el mismo formato que en GitHub.
- Una **prueba automática** que simula pasar de una versión a la siguiente y comprueba que no se pierde nada.
- Los archivos grandes que se pueden volver a crear (`models/` y el índice `knowledge/`) no entran en las copias.

## 3. Carpetas del código (decisión 5)

Igual que en la versión en inglés: `server/maestro/` con `core/`, `nlu/`, `capabilities/`, `tools/`, `profiles/`, `knowledge/`, `observability/`, `learning/`, `persistence/`, `formats/`, `providers/` y `tests/`, más `server/integrations/maestro/`.

## 4. Carpetas de datos (decisiones 10 y 13)

| Carpeta | Qué guarda | En local (`data/`) | En GitHub |
|---|---|---|---|
| `songs/` | una carpeta por canción: `song.tidal`, `song.json`, `song.musicxml` | sí | configuración compartible (existe desde la 0.13) |
| `memory/` | memorias, casos y estilos (formato de la 0.19 sin cambios) | sí | configuración privada |
| `executions/` | registro de ejecuciones | sí | configuración privada (opcional, sin datos sensibles) |
| `learning/` | aprendizaje aprobado y evaluaciones | sí | configuración privada |
| `prompts/` | versiones de los prompts | sí | configuración privada |
| `sounds/` | medidas de sonido, recetas y elecciones | sí | no |
| `knowledge/` | índice FTS5 (se puede reconstruir) | sí | no |
| `models/` | modelo local incluido | sí | no |
| `backups/` | copias automáticas | sí | no |

Los ajustes (`config.json`) se quedan en local y nunca se suben, porque guardan los tokens.

## 5. Plan de versiones (decisión 6)

![Plan de versiones de Maestro Core](diagrams/release-plan.es.png)

Fuente: [diagrams/release-plan.es.puml](diagrams/release-plan.es.puml). Cada versión empieza solo cuando la anterior pasa su puerta. Quedan aparcados, hasta que las mediciones de la 0.26 digan otra cosa: TOON, embeddings, MCP/OpenAPI, el grafo paralelo y el analista por lotes. Los embeddings tienen ahora una condición medible: ver la sección 9, punto 6.

## 7. El número de pistas es un ajuste (0.25.1)

Desde la 0.25.1 el número de pistas es `config.json → tracks.count` (12 de serie, de 12 a 64, `server/tracklimit.py`). Cada versión siguiente debe leerlo en vez de suponer 12: pistas generadas, plantillas, importaciones y todo lo que elija ids `dN` libres usan `max_tracks` (en `/api/status` y en la sesión que recibe Maestro); las orbits de SuperDirt son `N + 1` (la última es la del teclado MIDI); la batería de referencia sigue en `d9..d12`. Es un ajuste del usuario: vive en la carpeta de datos y entra en las copias.

Lo mismo para todos los demás topes: son `config.json → limits` (`server/limits.py`, Ajustes → Límites). Un tope nuevo en la 0.26 o después se añade a `limits.DEFS` con su valor de serie y su rango seguro, nunca fijo en el código.

## 8. Estado de la numeración (26-11-2026)

La 0.25.0 (datos a salvo) y los parches 0.25.1–0.25.3 (pistas configurables, límites, ajustes en vivo) ya están publicados. La numeración del plan no cambia: el siguiente hito es la 0.26 «Medir», publicada como 0.26.0 (`server/ledger.py`, `GET /api/ledger`, `data/executions/executions.db`). Las 0.27–0.31 siguen como en la sección 5.

## 9. Mejoras de la auditoría RAG (02-12-2026)

Victor pasó una lista de comprobación de arquitectura RAG (regla de complejidad mínima: cada pieza debe arreglar un fallo medido) sobre Maestro el 02-12-2026 y aprobó añadir sus mejoras al plan. No apareció ningún antipatrón grave: la búsqueda por palabras FTS5/BM25 con alias ES↔EN y secciones padre–hijo sigue siendo el núcleo. El objetivo es bajar el **coste** (tokens de Claude) a medida que crecen skills, memorias y casos, no solo la velocidad.

| # | Mejora | Versión | Por qué |
|---|---|---|---|
| 2 | Ampliar `tests/fixtures/retrieval_gold.json` a ~100 consultas (≈15 % fuera de tema, y continuaciones como «ahora más lento»); añadir Recall@5 y MRR a `tools/knowledge_bench.py` | **0.27, primer paso** | Medir la búsqueda antes de cambiarla |
| 5 | El ledger guarda los ids de secciones, memorias y casos que recibió cada respuesta | **0.27, primer paso** | Distinguir si falla la búsqueda o la generación |
| 7 | Latencia p95 del camino parser + FTS5 en el ledger (objetivo < 50 ms) | **0.27, primer paso** | Que el camino de 0 tokens siga siendo rápido |
| 1 | Puntuación mínima absoluta para las skills (calibrada con el banco); si nada la pasa, no se manda texto de skills | 0.27 | Hoy solo hay un corte relativo (≥ 25 % de la mejor), así que las coincidencias flojas también cuestan tokens |
| 3 | Las fichas del Gateway (FAQ, plantillas de intención…) son un `kind` más dentro de las tablas de `knowledge_store`, no una tabla `gateway_fts` aparte | 0.27 | Un índice y una sola reconciliación |
| 4 | Cabecera de contexto sin IA (skill · ruta de encabezados) en cada sección hija indexada | 0.27 | Mejores aciertos con consultas cortas en español, 0 ms al buscar |
| 8 | Memorias y casos en su propio índice FTS5 privado, elegidos por parecido con el mensaje dentro de un presupuesto de tokens | 0.27 | Hoy `memory.relevant` manda las 12 más recientes por ámbito y `cases_for` compara palabras con los últimos 400: al crecer lo aprendido se pierden las antiguas útiles y las que no vienen al caso cuestan tokens |
| 10 | Traza por paso en el Monitor RAG, ampliando la 0.26.3 (que ya muestra la capa que responde cuando no hace falta IA): en **cada** paso, también cuando llega al LLM, qué encontró y dónde, y cada acierto de caché. Parser: regla y valores extraídos. Fichas del Gateway: id, archivo, % de cobertura y por qué se aceptó o descartó. Skills: secciones enviadas (skill · archivo · encabezado · líneas · puntuación) y las que quitó el umbral. Memorias y casos: cuáles y por qué. Biblioteca/índice: canciones y pistas encontradas. Cachés: aciertos y fallos de la caché de búsquedas web (`mcache`) y de la caché de prompts del LLM (tokens reutilizados frente a nuevos). LLM: llamadas, tokens de entrada/salida, segunda llamada `mas_skills` y qué pidió. Se guarda en el ledger (punto 5), así que el Historial también lo muestra | 0.27 | Victor quiere ver exactamente qué ahorró tokens y qué recibió aún el LLM |
| 9 | Juntar memorias casi iguales antes de aprobarlas | 0.30 | Que la memoria no crezca de más al ir aprendiendo |
| 6 | Búsqueda híbrida (BM25 + embeddings pequeños, RRF k = 60, ~65 % BM25) solo si el Recall@5 sobre paráfrasis no vistas baja de un umbral acordado; se vuelve a medir en cada puerta según crecen memorias y casos | aparcada, con condición medible | Complejidad mínima |

Las puertas cambian: la 0.27 exige además un Recall@5 no peor que la 0.26 y más «% respondido sin LLM»; todas las siguientes vigilan los «tokens por respuesta aceptada» según crece el corpus.

Descartado para esta app: reordenador cross-encoder (metería PyTorch en la app para 3–6 secciones), GraphRAG, ColPali, HyDE (rompe los términos exactos de Tidal), caché semántica de respuestas (la canción cambia en cada mensaje), compresión de contexto y reordenación de contexto largo (el contexto de skills ronda los 3k tokens) y bucles de agentes más allá del único `mas_skills` que ya existe.

**Estado 0.27.0 (2026-12-02).** Hechos los puntos 1, 2, 4, 5, 7, 8 y 10. Línea base con 98 consultas (código 0.26.3): Recall@5 90,4 %, MRR 0,48, cobertura 95,9 %, fuera de tema sin texto de skills 40,9 %; 0.27.0: Recall@5 90,4 %, MRR 0,48, cobertura 95,9 %, fuera de tema limpio 81,8 %. El suelo solo corta si además el mensaje no tiene vocabulario musical, porque las consultas de una palabra («snare», «tumbao») puntúan menos de 10 y son música. El punto 3 pasa a la 0.28: aún no hay registros de pasarela, se hace junto con ella.

**Estado 0.29.0 (2026-12-02).** Entregada como `server/capabilities.py` + `server/data/capabilities.json`: bajo, ritmo y armonía de 8 géneros se construyen en local (completo → 0 llamadas a la IA); una petición creativa deja el borrador *parcial* con dos huecos (`slot-1` nota de paso, `slot-2` final) que rellena una llamada mínima a la IA validada por el anfitrión (solo los huecos pedidos, ±12 semitonos, valores por defecto si falla). Medido con `tools/capability_bench.py`: 24/24 peticiones completas en local. No medible aquí: la puerta de calidad A/B a ciegas (hay que escuchar) ni los tokens reales por cuenta; el ahorro indicado es una cota inferior (solo el prompt de sistema de Maestro, ~2.300 tokens).

**Estado 0.30.0 (2026-12-02).** Entregado: tabla `mevidence` (pruebas por candidata), detección de casi duplicadas (`memory.similarity`; ≥ 0,75 refuerza la memoria existente en vez de crear una copia, ≥ 0,5 se sugiere fusionar, las negaciones nunca coinciden, los ámbitos nunca se mezclan y lo escrito a mano se guarda tal cual), `Store.merge` (se deshace desde el Registro), `GET /api/learning` y la pestaña Learning Lab. Puerta «nada se activa sin aprobación»: `memory.auto_approve` pasa a estar desactivado por defecto. Pendiente: carpeta `learning/` propia y evaluaciones (llegan con el repo privado de la 0.31).

**Estado 0.31.0 (2026-12-02).** Entregado como `server/datarepo.py`: áreas `memory/`, `learning/` (pruebas + candidatas), `executions/` (opcional) y `prompts/` (manifiesto con hashes de los módulos de prompt) en un repositorio privado, comprobación de privacidad antes de cada subida y restauración (`github.test`), vista previa/aplicar que solo añade lo que falta, y nunca `config.json` ni tokens. La puerta «restaurar todo en otro ordenador» la cubre `tests/test_datarepo.py` con un GitHub falso en memoria (memorias, candidatas, pruebas, ejecuciones, manifiesto de prompts); **no** se ha probado contra GitHub real desde aquí. El manifiesto de prompts registra versiones; restaurar no sustituye los prompts (van con la app). Con esto se cierra Maestro v2 0.27–0.31.
