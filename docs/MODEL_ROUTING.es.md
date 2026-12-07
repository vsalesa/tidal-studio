# Elección de modelo y esfuerzo

Elige el modelo más barato y el esfuerzo más bajo que puedan hacer el trabajo. Empieza ahí y sube solo si el resultado falla.
Versión en inglés: [MODEL_ROUTING.md](MODEL_ROUTING.md).

La tabla de abajo se genera desde `.claude/model_weights.json`. Se cambia con la skill `model-weights` (`python3 .claude/skills/model-weights/weights.py set <id-tarea> <modelo> <esfuerzo>`), nunca a mano. La misma skill muestra el uso de tokens por modelo (`weights.py usage`).

## Niveles de esfuerzo

- `low`: el cambio es local y la respuesta está en un solo sitio. Edita o responde directamente.
- `medium`: el cambio afecta a varios archivos, o necesita un plan corto antes.
- `high`: hay que seguir el flujo entre módulos, valorar opciones de diseño o comprobar un comportamiento delicado.

<!-- weights:start -->
| Tarea | Ejemplos en este repo | Modelo | Esfuerzo | Por qué |
|---|---|---|---|---|
| Config, hooks, docs | `.claude/settings.json`, una línea del README, `CLAUDE.md` | Sonnet 5.5 | low | Mecánico, nada que planificar |
| Arreglo de un archivo | Etiqueta mal escrita en `web/`, errata en un prompt de `server/assistant.py` | Sonnet 5.5 | low | Un solo archivo, arreglo claro |
| Consultas y preguntas | Dónde `skills.py` elige una skill; qué envía `engine.py` a SuperCollider | Haiku 5.5 | low | La respuesta está en el código; Graphify la encuentra |
| Renombrados | Renombrar un helper usado en un solo módulo | Sonnet 5.5 | low | Mecánico |
| Funcionalidad en varios archivos | Nueva opción leída en `server/app.py` y mostrada en `web/` | Sonnet 5.5 | medium | Plan entre archivos, sin diseño profundo |
| Trabajo de UI | Nuevo panel, botón o estado en `web/` | Sonnet 5.5 | medium | Decisiones locales de diseño y estado |
| Bug no trivial | Comportamiento que abarca dos o tres módulos | Sonnet 5.5 | high | Seguir el flujo entre módulos antes de editar |
| Arquitectura | Cómo Maestro planifica y elige skills (`assistant.py`, `skills.py`) | Opus 5.5 | high | Compromisos y decisiones de diseño |
| Refactor transversal | Cambiar una capa usada por varios módulos del servidor | Opus 5.5 | high | Muchas dependencias que mantener coherentes |
| Depuración difícil | Un bug que un modelo más barato ya no logró arreglar | Opus 5.5 | high | Hacen falta hipótesis nuevas, no más de lo mismo |
<!-- weights:end -->

## Roles: Opus orquesta, Sonnet trabaja

- Sonnet es el trabajador por defecto para casi todo: código, docs, capturas, tests. Haiku solo para consultas triviales.
- Opus solo orquesta: planifica, divide y revisa, y delega con la herramienta Agent toda implementación, consulta, captura o documentación. Se queda solo con arquitectura, refactors transversales y depuración difícil.
- `.claude/agents/implementer.md` (Sonnet, medium) y `.claude/agents/researcher.md` (Haiku, low, solo lectura) hacen que delegar sea una llamada: `Agent(subagent_type="implementer", prompt=...)`.
- `.claude/hooks/model_routing.py` refuerza el recordatorio (aviso, nunca bloqueo, para no romper subagentes): inyecta esta tabla al iniciar y en cada prompt, y avisa cuando una sesión principal en Opus usa Edit, Write o un comando de tests/build. Las llamadas de subagentes se ignoran.

## Escalado

1. Busca la fila de la tarea y usa su modelo y su esfuerzo.
2. Si el resultado falla (tests en rojo tras dos arreglos, o respuesta incorrecta), sube un nivel de esfuerzo con el mismo modelo: `low` -> `medium` -> `high`.
3. Si sigue fallando en `high`, pasa al modelo siguiente y empieza en `medium` (Sonnet) o `high` (Opus).
4. Empieza directamente con Sonnet u Opus si la tarea toca 5 o más archivos.
5. Nunca subas el esfuerzo para suplir datos que faltan. Explora primero con Graphify.

## Subtareas en varios niveles

Una petición puede dividirse, y cada subtarea otra vez, hasta dos niveles por debajo de la petición (petición -> tarea -> subtarea). Cada hoja usa su fila de la tabla.

1. Divide solo si las partes son independientes y tienen dificultad distinta. Una parte que toca un archivo o un paso se hace directamente: explicar la tarea a un subagente cuesta más que hacerla.
2. Las partes que editan el mismo archivo se ejecutan en secuencia, nunca en paralelo.
3. Una subtarea del último nivel no se vuelve a dividir.
4. Cada subtarea indica qué devuelve y un límite de tamaño (por ejemplo, "hasta 10 rutas de archivo").
5. El padre integra los resultados con Sonnet `medium`, o con Haiku `low` si solo los concatena.
6. Una subtarea que falla escala sola, con las reglas de escalado. No se rehacen las subtareas hermanas.
7. En Claude Code, las subtareas se ejecutan como subagentes con el parámetro `model`, en paralelo solo si son independientes.

## Ahorro de tokens

- Explora el código con Graphify antes de grep o Read.
- Usa Context7 para la documentación de librerías.
- Ejecuta solo los tests del código que cambiaste.
- Genera instaladores y regenera README y capturas solo en las versiones.
