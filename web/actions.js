import { setParam } from "./controls.js";
import { setMix } from "./mixer.js";
// REGISTRO ÚNICO de acciones del cliente (el mismo catálogo que sirve server/tools.py en GET /api/tools).
// Todo lo que una tarjeta de Maestro dispara (mover un parámetro, elegir una opción, silenciar, restaurar…) pasa por
// runAction(nombre, args, {mi}): los botones, el enrutador de reglas, Maestro y los tests usan los mismos manejadores.
// Cada acción lleva `undoable` y `needs_confirm`; los esquemas JSON viven en el servidor (tools.py).
// Para añadir una acción: `_action(...)` en server/tools.py y un defineAction con el mismo nombre aquí
// (tests/test_tools.py comprueba que las dos listas coinciden). `ctx` lo aporta app.js con bindActions().

const REG = {};
let ctx = null;
export function bindActions(c) { ctx = c; }
export function defineAction(name, meta, handler) { REG[name] = { name, ...meta, handler }; }
export const actionNames = () => Object.keys(REG);
export const actionMeta = (name) => (REG[name] ? { name, undoable: REG[name].undoable, needs_confirm: REG[name].needs_confirm, kind: REG[name].kind } : null);

// Esquemas del servidor (para validar los argumentos de una llamada que no viene de un botón, p. ej. de Maestro)
let SCHEMAS = null;
export async function loadSchemas(fetcher = fetch) {
  try { const d = await (await fetcher("/api/tools")).json(); SCHEMAS = Object.fromEntries(d.actions.map((a) => [a.name, a])); } catch { SCHEMAS = null; }
  return SCHEMAS;
}
export function checkArgs(name, args) {
  const a = SCHEMAS && SCHEMAS[name];
  if (!a) return [];
  const errs = [];
  for (const k of a.schema.required || []) if (args == null || args[k] === undefined) errs.push(`${k} is required`);
  return errs;
}

// Ejecuta una acción. `o.mi` = índice del mensaje del chat desde el que se dispara (la tarjeta): sus cambios se agrupan
// en UN paso del historial. Devuelve {ok, ...} (nunca lanza por un argumento malo).
export function runAction(name, args = {}, o = {}) {
  const a = REG[name];
  if (!a) return { ok: false, error: `unknown action ${name}` };
  if (!ctx) return { ok: false, error: "actions not bound" };
  const errs = checkArgs(name, args);
  if (errs.length) return { ok: false, error: errs.join("; ") };
  try { return { ok: true, ...(a.handler(args, { ...o, ctx }) || {}) }; } catch (e) { return { ok: false, error: String(e && e.message || e) }; }
}

const track = (id) => ctx.state.tracks.find((t) => t.id === id);
const BAND = { vol: "vol", low: "low", mid: "mid", high: "high" };
const E = { undoable: true, needs_confirm: false, kind: "edit" }, V = { undoable: false, needs_confirm: false, kind: "view" };

defineAction("track.set_param", E, ({ id, param, value }, { mi, ctx }) => {
  const t = track(id); if (!t) return { ok: false, error: "no such track" };
  ctx.edit(mi, () => { t.code = setParam(t.code, param, value); return t; });
});
defineAction("track.set_code", E, ({ id, code }, { mi, ctx }) => {
  const t = track(id); if (!t) return { ok: false, error: "no such track" };
  ctx.edit(mi, () => { t.code = code; return t; });
});
defineAction("track.mute", E, ({ id, on }, { mi, ctx }) => { if (!track(id)) return { ok: false, error: "no such track" }; ctx.mute(mi, id, on); });
defineAction("track.solo", E, ({ id, on }, { ctx }) => { if (!track(id)) return { ok: false, error: "no such track" }; ctx.solo(id, on); });
defineAction("track.open_card", V, ({ id }, { ctx }) => ctx.openCard(id));
defineAction("transport.set_bpm", E, ({ bpm }, { mi, ctx }) => ctx.edit(mi, () => { ctx.setBpm(bpm); return null; }));
defineAction("mix.set", E, ({ id, ...bands }, { mi, ctx }) => {
  ctx.edit(mi, () => {
    let touched = null;
    for (const [k, v] of Object.entries(bands)) if (BAND[k] && typeof v === "number") touched = setMix(ctx.state, id, BAND[k], v);
    return touched || "all";
  });
});
defineAction("mix.reset", E, ({ id }, { ctx }) => ctx.resetMix(id));
defineAction("variants.audition", V, ({ k }, { mi, ctx }) => ctx.audition(mi, k));
defineAction("variants.pick", E, ({ k }, { mi, ctx }) => ctx.pickVariant(mi, k));
defineAction("ideas.try", E, ({ id }, { ctx }) => ctx.ideas.try(id));
defineAction("ideas.keep", E, (_a, { ctx }) => ctx.ideas.keep());
defineAction("ideas.undo", E, (_a, { ctx }) => ctx.ideas.undo());
defineAction("chat.restore_card", E, ({ message }, { ctx }) => ctx.restoreCard(message));
