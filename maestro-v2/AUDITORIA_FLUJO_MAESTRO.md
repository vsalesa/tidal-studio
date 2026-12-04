# Auditoría del flujo de Maestro

## Handoff for Claude Code

Audit Maestro’s fast paths in Tidal Studio. **Review only: do not modify files.** Use the current checkout and report the commit reviewed; the reference report below is pinned to 0.34.1.

Start at `POST /api/chat` in `server/app.py`. Compare each early return with the full `_chat()` path and trace both through `askLLM()` / `applyChanges()` in `web/app.js`. Inspect `server/router.py`, `server/gateway.py`, `server/capabilities.py`, and `server/ledger.py` as needed.

Trace four examples:

1. “¿Qué canciones usan bd?”
2. “Pon el tempo a 100” and “Quita la pista d3”.
3. “Hazme un bajo de salsa en re menor”, with and without “más interesante”.
4. An ambiguous request that falls through to the full provider path.

For each, show which layer resolves it, which layers it skips, whether it calls the local model or a remote provider, what validations run, and whether the UI applies, previews or blocks the result.

Verify three things:

- **Locks and safety:** Check BPM lock, partial track lock, missing track, and a song edited while the response is pending. Does bypassing `router.validate()` change any guarantee?
- **Latency:** Can the local model run before a deterministic capability that would have resolved the request anyway?
- **Accounting:** Does a hybrid slot-filling call appear in the main ledger’s remote call and token totals, or only in the capability trace?

Return a compact table, file:line evidence, and the smallest fix and regression test for each confirmed gap. Distinguish intentional early returns from defects. Run existing relevant tests if available; state what you did not verify.

### Addendum: audit decision-linked learning

Review section 5 without implementing it. Trace current A/B/C votes, style saves, cases, and memory candidates: what is persisted, what the UI shows, and what reaches the prompt. Identify the smallest change to link a stable decision and option ID, factual musical features, and an in-chat approved micro-skill. Check deterministic routing before model inference without bypassing applicable validations, no full-chat retention, no attribution of inferred motives to the user, no activation across mismatched scopes, and no new default remote call on retrieval. Propose focused regression tests and separate verified behavior from the design.

---

## Informe de referencia: Maestro Core: cómo funciona y qué optimizar

**Tidal Studio · corte de revisión: 3 de diciembre de 2026.** La referencia es [main en `18c78d8b`](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/packaging/VERSION), donde el código declara 0.34.1. El informe cubre el camino agéntico y las funciones de producto que lo alimentan, no todos los cambios de interfaz. Es una revisión de código, pruebas existentes y PR: no se ejecutó el estudio, no se midieron tus sesiones y no se modificó el repo.

## Resumen ejecutivo

**Maestro ya es una cascada híbrida.** Python puede contestar o construir cambios sin un LLM, un modelo pequeño opcional reconoce dos tipos de orden, una capacidad puede pedir al proveedor solo dos notas, y el proveedor completo entra cuando hace falta creatividad o contexto. El navegador coordina los planes y aplica los cambios. No necesitas añadir otro orquestador para aprovechar esa arquitectura.

**Mi orden de trabajo:** primero medir todas las llamadas; segundo resolver en local lo que ya es determinista antes de encender el modelo local; tercero recuperar contexto según el tipo de petición. Mantendría los candados y la revisión de memorias. No empezaría metiendo una base vectorial, GraphRAG ni un equipo de subagentes.

**La primera corrección tiene una razón concreta:** un bajo híbrido puede llamar al proveedor y aun así acabar como «local» en el chat. La llamada figura en la traza de la capacidad, pero no se registra como llamada en la capa `llm` que usa el ledger principal. Por inspección, eso puede inflar el porcentaje «sin IA» y subestimar tokens. Antes de decidir qué capa retirar, arreglaría el contador y lo probaría con un proveedor simulado.

## 1. Recorrido real de una petición

1. **El navegador envía contexto.** `askLLM` manda el historial y un estado de sesión con pistas, BPM, candados, estilo, curso y, cuando aplica, plan o partitura. `/api/chat` abre una traza y observa si el último mensaje propone una memoria, salvo dentro de un paso de plan.
2. **El servidor intenta resolverla en local.** Orden actual: reglas sobre canciones → Gateway (parser exacto y, si está activado, modelo local) → capacidades musicales → acuse de memoria o guardado de estilos inequívoco → ruta completa. Algunos atajos se desactivan en pasos de plan. Importante: con el modelo encendido, una petición de bajo que el modelo no sabe ejecutar puede invocarlo antes de acabar en la plantilla local.
3. **Si necesita al proveedor, reúne contexto.** Busca pistas relacionadas, recoge inventario de sonidos e instrumentos y selecciona memoria, casos y secciones de skills. Compone el prompt con estado de sesión e historial acotado: hasta 24 mensajes en el flujo normal y 6 en un paso de plan. En modo corto la respuesta apunta al resultado musical y a un JSON reducido.
4. **El proveedor devuelve una propuesta estructurada.** Puede traer cambios, variantes, plan o una petición de secciones adicionales. Para esta última, el servidor puede hacer una segunda llamada. Un plan genera llamadas separadas por paso. El proveedor es configurable; «Claude» no significa necesariamente que cada ruta use Claude Code.
5. **La aplicación decide qué aplicar.** El servidor interpreta la salida y filtra cambios de la ruta completa según candados. Las rutas rápidas devuelven el mismo formato de cambio y aplican sus comprobaciones propias. La interfaz evita aplicar automáticamente ciertos cambios si la canción se editó mientras esperaba, y ofrece deshacer. Las variantes ofrecen escucha y elección; una respuesta directa puede aplicarse sin un clic adicional.

Fuentes: [entrada de chat](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/app.py#L2106-L2190) · [construcción del contexto](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/app.py#L941-L1085) · [ensamblaje de mensajes](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/assistant.py#L323-L364) · [segunda llamada y validación](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/app.py#L1093-L1150) · [aplicación en interfaz](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/web/app.js#L1985-L2059).

## 2. Qué hace cada pieza

### 2.1 Reglas, canciones y comandos exactos

El índice SQLite de canciones es una copia de consulta, no la fuente que edita la música. Sirve para listar canciones, buscar y localizar dónde se usó un sonido. Esas consultas salen sin modelo. También puede aportar pistas de otras canciones como contexto, sin responder por sí mismo. El parser exacto reconoce, entre otras formulaciones en ES/EN, «pon el tempo a 100» y «quita la pista d3». Comprueba rango de BPM, existencia de la pista y candados. Una pista bloqueada en parte tampoco se elimina.

**Optimización:** ampliar solo lecturas y comandos claros, por ejemplo una consulta tipada del BPM o los candados. Devolver una razón si no se puede actuar y no dejar que una negativa determinista se convierta en una edición creativa. [Router](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/router.py#L82-L190) · [Índice de canciones](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/songindex.py).

### 2.2 Gateway y modelo local opcional · 0.28 / 0.33

El Gateway traduce un mensaje a `speech_act`, intenciones, argumentos, evidencia literal, confianza y abstención. Aunque la ficha admite varias intenciones, **solo ejecuta una orden exacta de tempo o borrado de pista**: exige un tipo permitido, confianza mínima configurada (0,8 de serie), evidencia presente en el mensaje y argumentos válidos. Lo demás sigue por la cascada. El modelo local no es el compositor general ni hay un paso dedicado de Haiku en esta cadena de chat. El runtime usa `llama-server` en la propia máquina; detecta el equipo, descarga y verifica motor y pesos, y los carga bajo demanda. «Sin tokens facturados» no significa sin demora ni consumo de memoria.

**Optimización:** separar latencia de arranque en frío, latencia en caliente y beneficio real de desviar llamadas. Antes de ampliar los comandos, exigir que el argumento esté respaldado, no solo que exista un fragmento literal cualquiera. [Gateway](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/gateway.py#L48-L134) · [Runtime](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/localmodel.py) · [Instalador local](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/localsetup.py) · [Límites](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/limits.py#L32-L50).

### 2.3 Capacidades híbridas · 0.29

Bajo, ritmo y acordes usan plantillas locales de género, tonalidad, instrumentos y asignación de pistas. En el camino de bajo creativo, Maestro fija anclas armónicas y ritmo; el proveedor recibe una petición de hasta 60 tokens de salida para dos huecos, y el anfitrión valida la respuesta y usa notas por defecto si no puede aprovecharla. Los acordes y el ritmo de esta ruta no delegan esos huecos al LLM. El benchmark recorre 24 combinaciones de capacidad y género, según la documentación; comprueba que sale una pieza, **no** que suene mejor ni cuánto ahorra un usuario real.

**Optimización:** detectar primero las capacidades inequívocas y diferenciar en métricas `determinista`, `modelo_local`, `híbrida_remota` y `proveedor_completo`. Confirmar calidad por género con escucha ciega. [Capacidades](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/capabilities.py#L176-L270) · [Catálogo de plantillas](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/data/capabilities.json) · [Benchmark](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/tools/capability_bench.py).

### 2.4 Skills y RAG de conocimiento · 0.20–0.27

Las skills son Markdown de conocimiento y pueden venir incluidas o por plugins; **son instrucciones y referencias, no herramientas ejecutables por defecto**. Se indexan en SQLite/FTS5 con secciones y procedencia. La selección combina vocabulario musical ES/EN, coincidencia léxica, contexto y señales de género, rol o tarea. Puede adjuntar el padre o excepciones cuando un fragmento solo pierde contexto. Aplica presupuesto y umbrales, con tratamiento para skills fijadas y para vocabulario musical. Los modos de índice, comparación y alternativas están en `skills.py`; no encontré una base vectorial en esta ruta.

**Optimización:** no subir todos los presupuestos. Primero evaluar filtros y contexto por sección; luego embeddings locales solo para paráfrasis o consultas bilingües que FTS5 pierde. Si se escala, hacerlo una vez y registrar qué mejoró. [Selector de skills](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/skills.py#L477-L506) · [Índice](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/knowledge_store.py) · [Ranker y presupuesto](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/knowledge_retrieve.py#L253-L368) · [Petición de secciones extra](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/app.py#L1111-L1132).

### 2.5 Memoria, Mis estilos, casos y Learning Lab · 0.18–0.30

Son objetos distintos. **Memoria**: preferencias explícitas o candidatas aprendidas de chat/elecciones. **Mis estilos**: plantillas musicales reutilizables que puedes guardar desde una canción u opción. **Casos**: ejemplos anteriores que se recuperan por similitud cuando ayudan. Learning Lab muestra evidencias y permite aprobar, editar, descartar o fusionar; la aprobación automática de casos claros existe como ajuste, pero **está desactivada por defecto**. En lectura, las memorias aprobadas se filtran primero por ámbito; canción y curso entran antes que género o globales. El presupuesto de memoria de 450 tokens de serie no es un tope estricto para el bloque prioritario de canción/curso: el código lo añade hasta su límite de entradas sin consultar el presupuesto.

**Optimización:** conservar el aislamiento por ámbito y probar una regla en sombra antes de retirar aprobación. Una memoria no global con clave vacía se normaliza a global al guardarse; no ampliaría automatización hasta tratar ese caso como pendiente. Medir también qué memorias de canción son útiles de verdad, no solo cuántas caben. [Observación de chat](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/app.py#L2106-L2127) · [Retorno de estilos](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/app.py#L2166-L2183) · [Guardado y ámbitos](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/memory.py#L326-L338) · [Lectura de memoria](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/memory.py#L528-L561) · [Learning Lab](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/memory.py#L432-L444).

### 2.6 Planes, variantes, audio y control humano

El modo plan propone pasos; la interfaz ejecuta uno a uno y puede quedar pausada o continuar automáticamente. No equivale a varios agentes independientes. En la ruta de variantes puedes escuchar, elegir o votar a ciegas; el voto se puede exportar como JSONL. El crítico musical local aporta señales de ritmo, armonía y forma, no un veredicto de gusto. El inventario, las recetas, Sound Lab, importadores y las referencias musicales aportan hechos o material de base al compositor. «Desde MIDI sin estilo» es otro camino local: conservar/importar material no requiere rehacerlo con un LLM.

**Optimización:** cuando un paso del plan ya coincide con una capacidad segura, estudiar cómo reutilizarla sin perder pausa, trazabilidad ni deshacer. Para gusto musical, comparar tomas con la misma mezcla, tempo e instrumentación, y no dar por hecho que la interfaz A/B actual mezcla rutas sin adaptaciones. [Planes](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/web/app.js#L1933-L1967) · [A/B](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/README.es.md#L1095-L1105) · [Crítico local](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/critic.py#L189-L207) · [Inventario y recetas](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/app.py#L979-L1018) · [Importar y generar desde MIDI](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/midigen.py#L546-L577).

### 2.7 Proveedor, prompts, cachés y observabilidad · 0.24–0.33

Hay tres cosas diferentes: límite de contexto y modo corto; caché de proveedor cuando reutiliza un prefijo; y caché local de resultados de ciertas búsquedas. El Monitor explica capas, tiempos, fragmentos cargados, motivos de descarte, tokens del modelo local y tokens reportados por el proveedor. El ledger conserva por defecto 365 días de métricas y un extracto recortado, **no** un archivo íntegro de cada prompt. El repositorio privado guarda, si se habilita el área, un **manifiesto** de prompts con nombre, hash y tamaño; eso tampoco es un replay completo. Los «tokens evitados» del Monitor son una estimación, no una factura ni el resultado de una comparación A/B.

**Optimización:** medir cada intento de proveedor, incluidos huecos, reintentos, cancelaciones y pasos del mismo plan. Mantener el valor «no medido» distinto de cero. Separar `quién construyó la respuesta` de `quién consumió tokens o tiempo`; el mismo caso puede ser local de cara al resultado, pero tener coste remoto. [Cliente y adaptadores](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/llm.py#L653-L702) · [Caché local](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/mcache.py) · [Ledger](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/ledger.py#L1-L65) · [Estimación de ahorro](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/router.py#L192-L247) · [Huecos creativos](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/app.py#L2151-L2165).

### 2.8 Datos locales, copia privada, seguridad y empaquetado · 0.25–0.34.1

Los datos del usuario viven fuera de la aplicación. La copia privada de GitHub separa memoria, aprendizaje, ejecuciones y manifiesto de prompts. Comprueba que el repo sea privado antes de subir y permite vista previa de restauración. Esto mejora portabilidad y diagnóstico; **no** enriquece por sí solo el razonamiento en tiempo de ejecución. La capa de seguridad envuelve texto externo como datos, comprueba código Tidal en puntos del servidor y analiza el repo en CI. Son defensas parciales, no una garantía de que toda salida sea segura o correcta. El [PR #118](https://github.com/vsalesa/tidal-studio/pull/118) de empaquetado del motor no forma parte del commit analizado y se lista aparte; no cambia el Gateway ni el RAG.

**Optimización:** al introducir herramientas tipadas, reutilizar validaciones de ámbito, candados y permisos, y probarlas por igual en ruta local, híbrida y completa. Mantener la copia privada opcional y las trazas minimizadas. [Almacenamiento](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/paths.py) · [Copia privada y vista previa](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/datarepo.py#L148-L177) · [Guard](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/server/guard.py#L89-L174) · [CI de seguridad](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/.github/workflows/security.yml).

## 3. Qué dice el plan y qué hace la versión revisada

| Afirmación | Estado en el código |
|---|---|
| «Una llamada musical como máximo» | Objetivo, no regla global. Puede haber otra para `mas_skills`; un plan contiene varias peticiones. El relleno híbrido usa su propia llamada. |
| «El Gateway ejecuta varias intenciones» | La ficha admite varias, pero el camino local solo acepta una y de dos tipos. |
| «Haiku actúa como respaldo específico del Gateway» | No se ve en la cadena revisada; el fallo o abstención sigue hacia las capas existentes y, si procede, el proveedor configurado. |
| «Gratis, sin IA y sin coste son lo mismo» | No. Parser y plantilla no necesitan inferencia; el modelo local sí; el híbrido puede llamar al proveedor. |
| «Guardamos todos los prompts y las respuestas para reproducir una ejecución» | No lo demuestra el ledger: persiste extracto y métricas. El manifiesto de la copia privada versiona módulos, no guarda el intercambio completo. |
| «24/24 demuestra calidad musical» | Demuestra cobertura funcional del benchmark de plantillas. La calidad necesita escucha y resultados por género. |

Fuente del plan: [Decisiones de arquitectura](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/docs/maestro-v2/DECISIONS_2026-11-25.es.md#L7-L24).

## 4. Propuesta de optimización

| Prioridad | Cambio | Cómo sabría que funciona |
|---|---|---|
| **P0. Medir bien** | Contabilizar por separado LLM local, huecos remotos, generador completo y segunda llamada; agrupar pasos por plan y separar reales de estimados. | Un caso determinista registra cero llamadas, un híbrido registra una llamada al proveedor, y un caso con `mas_skills` registra dos. Latencia y uso ausente no se registran como cero. |
| **P1. Evitar trabajo antes del modelo** | Mantener lecturas/órdenes exactas primero y añadir un pase de detección de capacidades sin efectos. Moverlo antes del modelo local para casos claros; los ambiguos conservan la ruta existente. | Caso «bajo de salsa en re menor» no arranca el modelo local con la opción activada. Una petición ambigua o compuesta no se ejecuta por error. Ningún candado se rompe. |
| **P2. Recuperar por tarea** | Separar estado exacto, skills, memorias y ejemplos: cada uno con su filtro, presupuesto y condición para abstenerse. Comparar FTS5 actual, FTS5 con mejor contexto y búsqueda híbrida opcional. | Mejor respuesta con igual o menor coste a igualdad de proveedor; sin caída en Recall@5 por tipo de petición, sin cruces de ámbito y con menos segundas llamadas. |
| **P3. Convertir skills repetidas en herramientas** | Solo las tareas con entrada y estado verificables: lectura, cambios exactos, operaciones musicales acotadas. Contrato con tipos, validación, previsualización si procede y deshacer. | Pruebas de límites y composición; cero ediciones falsas observadas en los casos críticos y preferencia musical no inferior según criterio acordado. |

### Cómo lo validaría sin confundir ahorro con calidad

- **Intención y ejecución:** usar [intent_bench.py](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/tools/intent_bench.py) como punto de partida y probar también `/api/chat` de extremo a extremo. El script mide cobertura/precisión y muestra p95, pero su salida de éxito solo exige precisión y cero falsas ejecuciones: el p95 documentado no se hace cumplir en ese script. Añadir negaciones, seguimiento, petición compuesta, pista inexistente y candados parciales.
- **Recuperación:** conservar las 98 consultas del [bench y su corpus](https://github.com/vsalesa/tidal-studio/blob/18c78d8ba3bef398a0c8e77729b6672e6b942a60/tools/knowledge_bench.py) como referencia y añadir un lote reservado ES/EN: conceptos parafraseados, consultas sin respuesta, preferencias incompatibles y cambios de canción. Registrar Recall@5 y MRR, respuesta correcta con evidencia, llamadas y tokens de entrada/salida/caché, p50/p95 y tasa de abstención. Comparar la misma versión de proveedor, presupuesto y estado de canción.
- **Música:** comparar por pares plantilla, híbrido y ruta completa con el mismo encargo y estado inicial. Registrar por género voto a ciegas, empate, correcciones manuales y tiempo hasta una variante que quieras conservar. No inferir preferencias globales de un solo tema.
- **Decisión:** primero implantar solo la instrumentación. Con datos fiables, probar el cambio de orden detrás de un ajuste y por separado del cambio de RAG. Si empeoran mandatos exactos, candados, ámbito o resultado musical, volver al orden anterior. No hay motivo para retirar todas las confirmaciones a la vez.

**Conclusión:** el mayor salto no está en sumar otro modelo. Está en que Maestro sepa **cuándo leer un dato, cuándo ejecutar una herramienta, cuándo recuperar evidencia y cuándo pedir creatividad**, y que el Monitor demuestre el coste y la calidad de cada decisión.

## 5. Propuesta: aprendizaje por decisión y micro-skills

**Estado: diseño para auditar, no implementado.** Queremos reducir la dependencia del proveedor remoto y aprender de las elecciones musicales. No buscamos eliminar el LLM, conservar conversaciones completas ni convertir una elección en una regla general.

### Cascada: detener la búsqueda sin saltarse controles

Probar primero las rutas deterministas pertinentes: consultar el estado, resolver una orden exacta o ejecutar una capacidad musical local. Ante una petición compuesta, separar subtareas; no ocultar lo que quede sin resolver. Una ruta que resuelve la petición puede detener la cascada, pero conserva sus validaciones. Un candado es terminal para la acción bloqueada: no se escala para intentar hacerlo de otra forma. Distinguir «no sé resolverlo» de «sé qué pide, pero no está permitido». Usar el modelo local para desambiguar cuando aporte valor, y el proveedor remoto solo para el trabajo restante. El RAG selecciona fragmentos de skills; no ejecuta esas skills ni responde por sí solo.

### Micro-skill propuesta y aprobada en el chat

Al guardar una memoria, estilo o caso asociado al chat, proponer una micro-skill que compacte el **contexto inmediato de la decisión**: objetivo, ajustes relevantes, resultado elegido, motivo si se conoce, ámbito y condiciones de reutilización. Usar la petición, los cambios y la explicación musical ya disponibles. No copiar toda la conversación ni guardar razonamiento interno del modelo. Preparar la propuesta una vez, al guardar, con los datos disponibles y procesamiento local cuando sea posible; no añadir una llamada remota sistemática a cada guardado o recuperación.

Mostrar en el chat el texto que se va a reutilizar y su ámbito: **Aprobar · Editar · Descartar**. El estilo, caso o memoria se guarda con su flujo habitual; aprobar ese guardado no activa automáticamente la micro-skill. Una candidata pendiente o descartada no entra en prompts. Si el usuario corrige una pauta existente, proponer actualizarla con evidencia y versionado, no acumular reglas contradictorias.

Ejemplo ilustrativo, no preferencia confirmada: «Para palmas por alegrías en un arreglo parecido, conserva como base el patrón aprobado y varía los remates sin perder el compás». En otro proyecto, «palmas como la otra vez» podría recuperar tanto el criterio como el enlace al estilo. Bulerías no hereda la pauta solo porque comparte el género flamenco.

### La decisión es el nodo que une los datos

| Objeto | Qué guardar o enlazar |
|---|---|
| **Decisión** | ID estable, canción, intención compacta, contexto, selección, alternativas y momento. Enlazar el voto y los IDs de estilo, caso o memoria que nazcan de esa elección; no duplicar el material musical. |
| **Opciones A/B/C** | Identidad de cada alternativa y rasgos observables: densidad, registro y rango de altura, tempo, capas y variación. Medirlos sobre el material disponible localmente. No llamar «aleatoriedad» a la variación si no se ha comprobado el mecanismo que la produce. |
| **Micro-skill** | Instrucción, cuándo aplicarla, límites, justificación, evidencia, vínculo a las decisiones y estado/versiones. Distinguir el motivo explícito del usuario de una hipótesis de Maestro. |
| **Conceptos** | Frases y alias, género/palo, instrumentos, roles y canciones. Usar relaciones distintas para «es un palo de», «es un alias», «usa instrumento», «nació de» y «aplica a». |

Elegir B demuestra que B ganó esa comparación, no que ganó por tener menos notas si también cambiaron el registro y el ritmo. Para atribuir una preferencia a un rasgo, pedir el motivo o comparar opciones que solo varíen ese rasgo. Una sola decisión no generaliza una regla.

### Recuperación y aceptación

- Empezar con SQLite/FTS5 y relaciones explícitas, no otra base de datos. Buscar por la petición y el contexto actual; explorar pocas conexiones y filtrar por aprobación, ámbito y condiciones **antes** de incorporar la pauta. Una conexión sirve para **encontrar**, no para **autorizar** aplicación. Si hay conflicto o varias referencias plausibles, no elegir en silencio.
- Introducir solo la micro-skill compacta y abrir el estilo o caso si aporta algo. Mostrar en el Monitor qué decisión la sustenta y por qué se recuperó.
- Prueba de extremo a extremo: elegir B, guardarla como estilo, editar y aprobar la propuesta de micro-skill. Comprobar enlaces persistentes al voto y la opción exacta; recuperar la pauta para «palmas como la otra vez» en alegrías, pero no aplicarla a bulerías; comprobar que un voto sin motivo no atribuye una explicación al usuario, que las pendientes no entran en contexto y que la recuperación no llama al proveedor.
- Primer incremento: el recorrido de una variante A/B/C hasta micro-skill aprobada. Validarlo antes de extender el disparador común a memorias, casos y otros estilos. Mantener cualquier futura conversión de micro-skill en herramienta fuera de ese primer incremento.
