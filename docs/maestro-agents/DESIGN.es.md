> Borrador de diseño (español) de la red de agentes. **Manda lo último escrito**: al final, «Decisión final de arranque» (dos caminos y un check, sin modo sombra) sustituye a lo anterior sobre sombra y Productor. Diagrama: `docs/diagrams/maestro-agents.es.png`.

# Red de agentes de Maestro: diseño (borrador)

## Principio
Un rol atiende cada petición. Solo los planes encadenan roles. Si el router duda, entra el Maestro general de hoy. Sin código hasta tu visto bueno.

## Piezas
1. **Router (0 tokens).** Reglas y palabras clave ES/EN sobre el mensaje y los nombres de pista, más BM25 que ya existe en `server/skills.py`. Salidas: Ritmo, Armonía y melodía, Mezcla y efectos, Productor (petición grande) o General (duda). Puede usar el modelo local de la 0.33 como desempate gratuito.
2. **Roles como perfiles** en `server/roles/<rol>.json`: prompt corto (~1.500 caracteres), esquema de salida acotado (solo sus pistas y parámetros), secciones de skills permitidas, modelo y esfuerzo (Haiku o Sonnet bajo; Productor con modelo potente).
3. **Contexto mínimo.** Cada rol recibe solo sus pistas, el BPM y la tonalidad, y los últimos 4 mensajes. Sin variantes, fetch, plan ni partitura salvo que el rol lo pida.
4. **Productor.** Solo para peticiones grandes. Escribe el plan una vez (hoy `PLAN_PROMPT`) y asigna un rol por paso. Reutiliza el modo plan, Reintentar/Saltar y Cancelar de la 0.10.
5. **Reserva.** Si el JSON de un rol es inválido o el router tiene baja confianza, se llama al Maestro general una sola vez. Nunca hay más de un reintento.
6. **Críticos opcionales (apagado por defecto).** Validación determinista primero (código Tidal y samples existentes); un rol Crítico con modelo barato solo si Victor lo activa.

## Coste estimado (hipótesis a medir)
- Petición puntual: de 8.000-12.000 a 2.000-3.500 tokens de entrada (-60 a -75 %).
- Petición grande: igual que hoy más una llamada de router gratis; el ahorro viene de los pasos, que ya son ligeros.
- Riesgo: un error del router cuesta un turno. Mitigación: reserva y registro de aciertos en el Monitor.

## Sección gráfica (regla de Victor)
Tarjeta en el Monitor «Agentes»: rol elegido por mensaje, confianza del router, tokens por rol y ahorro frente al Maestro general, aciertos y reservas. Captura en inglés en cada release.

## Plan por fases (cada una medible)
0. **Medición**: 20 peticiones reales con `claude -p`, tokens hoy frente a roles simulados. Si el ahorro es < 40 %, se para.
1. Router + 3 roles + reserva + tarjeta del Monitor (0.35).
2. Productor con roles por paso.
3. Críticos y paralelo, solo si los datos lo justifican.

## Preguntas abiertas
- ¿Aceptas empezar por la fase 0 antes de programar?
- ¿Qué modelo por rol? Propuesta: Haiku bajo para Mezcla, Sonnet bajo para Ritmo y Armonía, modelo potente solo para el Productor.
- Los diagramas siguen tu regla PlantUML a SVG a PNG. Falta renderizar, ver el mensaje.

## Reducción de riesgos (añadido)
| Riesgo | Mitigación |
|---|---|
| El router elige mal el rol | Umbral de confianza: bajo el umbral va al Maestro general. Modo sombra: el router decide y se registra, pero responde el Maestro actual, hasta tener ≥95 % de aciertos en el banco. Banco de 100 peticiones ES/EN con rol esperado (como `tools/intent_bench.py`), como puerta de CI. |
| El rol no ve contexto que necesitaba | Cada rol declara qué pistas lee. Si su respuesta pide algo fuera (`necesita_contexto`), una sola escalada al General. |
| Dos roles pisan la misma pista | Cada pista tiene un único dueño por rol. Cambios con hash de pista (ya previsto en 0.15): si el hash cambió, se descarta el cambio. |
| JSON inválido o código Tidal roto | Validación determinista antes de aplicar. Si falla, un reintento y luego General. Deshacer ya existe. |
| Coste mayor que hoy (reintentos o escaladas) | Tope de 2 llamadas por petición. Monitor muestra tokens por rol y escaladas. Interruptor global «Red de agentes» y fallback automático si las escaladas superan el 25 %. |
| Calidad musical menor | Prueba A/B ciega de Victor (como la 0.29) antes de activarla por defecto. Nunca se afirma que suena mejor sin sus votos. |
| Regresión | Despliegue gradual: apagada, sombra, solo Ritmo, los 3 roles. Cada fase detrás de un ajuste y con pruebas solo del código cambiado. |
| Deriva de prompts entre roles | Reglas comunes en un único bloque compartido (DRY) y tests que comprueban que cada rol lo incluye. |
| Seguridad (texto externo en prompts) | Reutilizar `guard.UNTRUSTED_PROMPT` en todos los roles. |

## Modelo por rol: local primero, Claude después (añadido)
Cada rol y cada director declara una lista ordenada de motores, por ejemplo `["local", "haiku", "sonnet"]`.
- **Local (0.33, gratis, Monitor capa `local_model`)** para lo mecánico: especialistas de EQ/volumen, reverb, bombo/caja, desempate del router, validación de JSON.
- **Claude** (Haiku o Sonnet, esfuerzo bajo) para lo creativo o ambiguo: melodía, armonía, Productor.
- **Escalada:** si el modelo local no está instalado, tarda más del límite, devuelve JSON inválido o el código no pasa la validación, el mismo rol se reintenta una vez con el siguiente motor de su lista. Tope total de 2 llamadas por petición.
- **Seguridad de calidad:** un rol solo usa el local por defecto si supera el banco de pruebas con ese modelo (tasa de JSON válido y de aciertos). Si no, su lista empieza en Claude.
- **Ajustes y Monitor:** ajuste por rol «Preferir modelo local» y tarjeta con tokens gratis frente a pagados por rol. Sin modelo local instalado todo cae a Claude sin errores.
- Se reutiliza el cliente `server/localmodel.py` y la capa de proveedores de `server/llm.py`; no hace falta un cliente nuevo.

## Configuración de agentes: recomendada y ajustable (añadido)
**Perfil inicial recomendado («Equilibrado»):** local para Mezcla y efectos, bombo/caja/hi-hat, router y desempate; Claude Haiku bajo para percusión latina y bajo; Claude Sonnet bajo para armonía, melodía y estructura; modelo potente solo para el Productor. Sin modelo local instalado, todo cae a Claude.
**Otros perfiles de un clic:** «Ahorro máximo» (todo lo posible en local), «Calidad máxima» (todo en Claude), «Personalizado».
**Por rol, editable:** motor preferido y lista de reserva, esfuerzo, activado/desactivado (si se apaga, lo atiende el Maestro general), límite de tokens y umbral de confianza del router. Botón «Restablecer recomendado» por rol y global, e indicador de qué roles han pasado el banco de pruebas con el modelo local elegido.
**Almacenamiento:** `config.json` bajo `agents {profile, roles{<id>{engines, effort, enabled}}}`, con la recomendación en código y solo las diferencias guardadas.

## Rediseño de Ajustes: pestañas y ancho (añadido)
**Nota:** este rediseño lo construye el hilo «Rediseñar ajustes con pestañas». Aquí solo queda la pestaña Agentes como futura pestaña de ese diseño; lo siguiente es contexto.
Hoy (`web/index.html`, `<dialog id="settings">`) es un diálogo estrecho con unas 12 secciones `<details>` apiladas, y hace scroll en escritorio.
- **Diálogo ancho** (~1100 px, 85 % de la altura de ventana) con **barra lateral de pestañas** a la izquierda y contenido a la derecha en 2 columnas. Solo el panel activo hace scroll, y solo si hace falta.
- **Pestañas propuestas:** IA y modelos (proveedor, modelo local, diagnóstico), Agentes (nuevo), Sonido (audio, capacidades, instrumentos), Datos (GitHub, repositorio privado, ubicaciones), Seguridad, Límites, Actualizaciones.
- **Buscador de ajustes** arriba y recuerda la última pestaña abierta. En pantallas estrechas las pestañas pasan a una barra superior.
- **Sin romper nada:** los `<div id="...-settings">` actuales (`lmod`, `cap`, `audio`, `sec`, `dr`, `limits`, `upd`) se mueven tal cual a su pestaña. Es un cambio de contenedor, no de lógica.
- **Sección gráfica (regla de Victor):** la pestaña Agentes incluye el diagrama vivo de roles con su motor y estado. Capturas en inglés de todas las pestañas en el release, como pide la regla de capturas.
- Maqueta primero (PNG) antes de programar, porque el diseño no es trivial.

## Reajuste automático según tus quejas (añadido)
**Idea:** tus comentarios en el chat de Maestro puntúan al especialista que respondió. Si un especialista falla de forma repetida, se propone cambiarle el motor por defecto.
1. **Señal.** Cada respuesta guarda en el ledger qué rol y motor la dieron. Se cuentan como fallo: «Deshacer» tras aplicar, una queja («eso está mal», «no suena bien»), una corrección que repite la petición, o un error de validación. Cuentan como acierto: aceptar sin deshacer y tus elecciones A/B. Un modelo local pequeño o una regla clasifica el comentario (queja, elogio, neutro) y a qué rol se refiere. Si no está claro, se pregunta con un chip en lugar de suponer.
2. **Valoración, no cambio inmediato.** Un fallo suelto no mueve nada. Una puntuación móvil por rol y motor (últimas ~20 respuestas) sube o baja con cada señal.
3. **Propuesta.** Con ≥3 fallos consistentes de un rol con un motor, y sin acierto contrario en esa ventana, Maestro propone en el Inbox: «Bombo/caja ha fallado 3 veces con el modelo local; ¿lo paso a Haiku?». Nunca cambia solo (misma regla de validación de memorias: ≥3 señales, un ámbito, aprobación).
4. **Elección del reemplazo.** El siguiente motor de la lista del rol, o el que mejor puntúe en el banco para ese rol. Se puede rebajar también al revés: si Claude acierta siempre en un rol, se propone probar el local en modo sombra.
5. **Reversible y visible.** Cada cambio queda en un historial con motivo y botón «Volver al anterior». La pestaña Agentes muestra aciertos y fallos por rol y motor, y los cambios sugeridos pendientes.
6. **Frenos.** Máximo un cambio automático propuesto por rol y semana, histéresis para no oscilar y un interruptor «Aprender de mis quejas». Los datos se guardan solo en tu equipo (SQLite de aprendizaje, no en la canción).
7. **Distinguir causa.** Si el fallo es del router (rol equivocado), se ajusta el router y no el motor del especialista.

## Atribución automática: quién cometió el fallo (añadido)
Tú solo dices qué falla; Maestro averigua el responsable. Sin LLM en la mayoría de casos.
1. **Procedencia en cada cambio.** Al aplicar una respuesta, el ledger guarda por cada cambio: rol, especialista, motor, pista, parámetros tocados, hash de la pista antes y después, y marca de tiempo. Así «de quién es cada nota o ajuste» se conoce con certeza, no se adivina.
2. **Localizar el objeto de la queja** (reglas, 0 tokens): pistas o instrumentos nombrados («el bajo»), parámetros y palabras clave («muy fuerte» a volumen, «sucio» a EQ o reverb, «no encaja» a armonía), y el tiempo del mensaje con la ventana de los últimos ~5 cambios aplicados.
3. **Puntuar candidatos.** Cada cambio reciente recibe una puntuación (coincidencia de pista + parámetro + recencia). Si el primero gana con claridad, se le atribuye el fallo.
4. **Si hay empate:** modelo local o Haiku como desempate sobre un resumen mínimo de los candidatos. Si sigue sin estar claro, un chip de una pulsación: «¿Te refieres a la reverb del bajo (Mezcla) o a las notas del bajo (Armonía)?». Máximo 3 opciones, nunca un interrogatorio.
5. **Fallo de varios roles o de nadie:** si el sonido nace de la suma («suena confuso»), se atribuye al Productor o al director del departamento, no a un especialista.
6. **Aprender el vocabulario:** cada confirmación de un chip refuerza el mapa palabra a rol, así que con el tiempo se necesitan menos preguntas. Es memoria local y propuesta en el Inbox como las demás.
7. **Fallo del router:** si el responsable correcto no era el rol que atendió, se anota como error del router y el caso entra en su banco.
8. **Medición:** acierto de la atribución con un banco de quejas etiquetadas (fase 0). Puerta: ≥90 % sin preguntar y ≥98 % contando el chip.

## Alcance del lanzamiento: todo antes de lanzar (Victor, 2026-12-05)
Decisión: no se lanza por fases. Una sola versión incluye todo lo de este documento. Las fases pasan a ser el orden de construcción interno; ninguna llega al usuario sola.
**Incluye:**
1. Router por reglas y BM25, Maestro general de reserva, Productor y planes por departamentos.
2. 5 directores deterministas y 6 especialistas, con prompts y esquemas de salida por rol, bloque común compartido y `guard.UNTRUSTED_PROMPT`.
3. Lista de motores por rol (local, Haiku, Sonnet, potente), escalada y tope de 2 llamadas.
4. Perfiles (Equilibrado, Ahorro máximo, Calidad máxima, Personalizado) y pestaña Agentes en el rediseño de Ajustes (hilo aparte, es dependencia).
5. Procedencia por cambio, atribución automática de quejas con chip, reajuste propuesto en el Inbox y su historial.
6. Hash por pista y un dueño por pista, validación determinista del código Tidal.
7. Tarjeta gráfica «Agentes» en el Monitor (rol, confianza, tokens por rol, gratis frente a pagados, escaladas, aciertos).
8. Bancos de pruebas: router (≥95 %), atribución (≥90 % sin chip), JSON válido por rol y motor, Qwen 1.5B/3B/7B.
9. Medición de tokens frente a hoy sobre 20 peticiones reales.
10. Documentación EN+ES, diagrama PUML a SVG a PNG, capturas de TODAS las pantallas (regla de release), pruebas solo del código cambiado.
**Puertas para lanzar (todas):** bancos en verde, ahorro medido ≥40 % en peticiones puntuales, 0 regresiones en las pruebas del Maestro actual y tu A/B ciega aprobada.
**Seguridad sin fases:** el ajuste «Red de agentes» (apagado, sombra, activo) sigue existiendo en la app. La versión sale con «sombra» por defecto hasta que tu A/B apruebe; es un ajuste, no una fase de lanzamiento.

## Umbrales de aprendizaje configurables (Victor, 2026-12-05)
Los números del reajuste no están fijos; viven en la pestaña Agentes (global, con valor por rol opcional) y en `config.json` bajo `agents.learning`:
- `fallos_para_proponer`: por defecto 3.
- `ventana_respuestas`: por defecto 20.
- `max_propuestas_por_rol_semana`: por defecto 1.
- `modo`: «proponer en el Inbox» (por defecto), «cambiar solo y avisar» o «solo registrar».
- `confianza_atribucion`: umbral del que se pregunta con chip (por defecto 0,7).
- `aciertos_para_probar_local`: por defecto 10 seguidos con Claude antes de proponer el modo sombra con local.
Cada uno con «Restablecer recomendado»; los cambios se aplican sin reiniciar.

## Monitor de calidad (Victor, 2026-12-05)
Panel «Calidad» dentro de la tarjeta Agentes del Monitor, con datos del ledger local. Mide calidad, no solo coste.
**Métricas por rol y por motor (ventana configurable):**
- Tasa de aceptación: respuestas aplicadas sin deshacer ni queja.
- Quejas y «Deshacer» por 100 respuestas, con el rol atribuido.
- JSON válido y código Tidal válido a la primera, y escaladas (cuántas veces hubo que pasar al siguiente motor).
- Aciertos del router: rol correcto frente a corregido; y acierto de la atribución (sin chip y con chip).
- A/B ciega: votos tuyos agregados por rol, y nota 1-5 opcional por respuesta (un clic).
- Calidad frente a coste: aceptación por 1.000 tokens pagados; ahorro frente al Maestro general.
- Latencia por rol (primer signo de vida y respuesta completa), con la medición del hilo de latencia.
**Vistas:** semáforo por rol (verde, ámbar, rojo según umbrales configurables), tendencia de 7 y 30 días, matriz rol por motor, lista de las últimas quejas con su atribución y un clic para ver la petición, la respuesta y el motor que la dieron.
**Alertas:** un rol en rojo, o una caída de aceptación de >15 puntos, aparece como aviso en el Monitor y en el Inbox con la propuesta de reajuste. Interruptor para que cualquier rol vuelva al Maestro general.
**Privacidad:** todo local; exportar a CSV opcional. Es la puerta de calidad del lanzamiento y la base de la A/B ciega.

## Decisión: sin modo sombra; Maestro es el director (Victor, 2026-12-05)
Sustituye lo dicho antes sobre el arranque en sombra y sobre el Productor.
- **La red sale activa.** No hay modo sombra, porque duplicar llamadas gasta demasiados tokens. El ajuste «Red de agentes» pasa a apagado/activo.
- **Maestro es el director general.** Reúne los papeles de Productor y de Maestro general: entiende la idea global, escribe los planes, reparte pasos a los directores de departamento, atiende las peticiones ambiguas o de baja confianza y es la reserva cuando un especialista falla. Es un solo LLM con su prompt actual, sin una entidad nueva.
- **Cadena:** Alumno, router sin LLM (peticiones claras van directas al director de departamento), Maestro (planes, ambiguas, reserva), directores de departamento, especialistas.
- **Seguridad sin sombra (reforzada):** puertas previas al lanzamiento (bancos de router, atribución, JSON válido por rol y motor, Qwen), la A/B ciega pasa a ser **antes del lanzamiento** y no después, escalada a Maestro con tope de 2 llamadas, interruptor por rol y global, monitor de calidad con alertas y vuelta automática de un rol a Maestro si cae su aceptación.
- **Coste:** sin pagar dos veces. La A/B previa se hace una vez con 20 peticiones, no de forma continua.

## Decisión final de arranque: ambos sistemas y un check (Victor, 2026-12-05)
Sustituye lo dicho sobre «sin sombra» y «solo activo».
- **Se conservan los dos caminos:** el Maestro actual (un solo LLM con todo el contexto) y la red de agentes. Un **check «Red de agentes»** en Ajustes, pestaña Agentes, elige cuál atiende. Por defecto **apagado**; Victor lo enciende y prueba, y lo apaga cuando quiera. Efecto inmediato, sin reiniciar.
- **Nunca los dos a la vez.** Cada petición la atiende un solo camino, así que no hay doble gasto ni sombra. Con el check encendido, el Maestro actual solo interviene como director y reserva (ya definido); con el check apagado, la red no se carga.
- **Sin trabajo duplicado (DRY):** los dos caminos comparten el mismo código: bloque común de reglas de los prompts, `guard.UNTRUSTED_PROMPT`, validación del código Tidal, aplicación y deshacer de cambios, selección de skills, ledger y Monitor, y el cliente de modelos (`llm.py`, `localmodel.py`). La red solo añade: router, directores, especialistas, perfiles de motores y el monitor de calidad. El Maestro actual no se reescribe: pasa a ser el director.
- **Comparación sin duplicar llamadas:** el ledger anota qué camino atendió cada petición, y el monitor de calidad compara aceptación, quejas y tokens entre «red apagada» y «red encendida» a lo largo de tus pruebas normales. Una A/B ciega opcional, de una sola vez, con las mismas peticiones, si quieres un veredicto limpio.
- **Cambio de puertas:** ya no hace falta A/B previa para lanzar; basta con los bancos de pruebas y la medición de tokens. La decisión de dejarlo encendido por defecto se toma con tus datos del monitor.
