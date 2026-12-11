import { controlsHTML, PARAMS } from "./controls.js";
// Adaptador A2UI -> plantillas de hoy (controlsHTML, card.js). El servidor (server/components.py) traduce el JSON de Maestro
// a mensajes A2UI v0.9 (catálogo básico + catálogo propio `tidal-studio`); aquí cada componente A2UI se convierte en la
// "ficha" que las plantillas de siempre ya saben pintar, así que el aspecto y el comportamiento no cambian y las tarjetas
// siguen siendo UNA sola pieza pintada por card.js. Los valores no viajan en los componentes: se leen de rutas del estado
// (/bpm, /pistas/d2/gain…) del modelo de datos; las plantillas siguen leyendo el estado vivo de la canción.
// El chat guarda el JSON de Maestro (`controles`), nunca A2UI: A2UI se pide al pintar y se guarda en memoria.
//
// Para añadir un componente: su entrada en server/components.py y aquí una función en FROM_A2UI (o un caso en Column).
// Un componente que este renderer no conoce se pinta como su texto de reserva (`fallback`), nunca desaparece.

export const getPath = (data, path) => String(path || "").split("/").filter(Boolean).reduce((o, k) => (o == null ? undefined : o[k]), data);
function setPath(data, path, value) {
  const ks = String(path || "/").split("/").filter(Boolean);
  if (!ks.length) return value;
  let cur = data;
  ks.slice(0, -1).forEach((k) => { if (typeof cur[k] !== "object" || cur[k] === null) cur[k] = {}; cur = cur[k]; });
  cur[ks[ks.length - 1]] = value;
  return data;
}

// Mensajes -> { comps: {id: componente}, root: [ids], data: modelo de datos }
export function readSurface(messages) {
  const s = { comps: {}, root: [], data: {}, catalog: null };
  for (const m of messages || []) {
    if (m.createSurface) s.catalog = m.createSurface.catalogId;
    if (m.updateComponents) for (const c of m.updateComponents.components || []) s.comps[c.id] = c;
    if (m.updateDataModel) s.data = m.updateDataModel.path && m.updateDataModel.path !== "/" ? setPath(s.data, m.updateDataModel.path, m.updateDataModel.value) : (m.updateDataModel.value ?? {});
  }
  s.root = (s.comps.root && s.comps.root.children) || [];
  return s;
}

const textOf = (v) => (v && typeof v === "object" ? "" : String(v ?? ""));
const trackFrom = (path) => (String(path || "").match(/^\/pistas\/([^/]+)\//) || [])[1];
const ext = (tipo, extra = {}) => (c) => ({ tipo, pista: c.track, ...Object.fromEntries(Object.entries(extra).map(([k, f]) => [k, f(c)])), explica: textOf(c.explica) });

// Componentes propios (catálogo tidal-studio) -> ficha de las plantillas de hoy
export const FROM_A2UI = {
  StepSequencer: (c) => ({ tipo: "pasos", pista: c.track, pasos: c.steps, sonidos: c.sounds || [], explica: textOf(c.explica) }),
  EveryBars: ext("cada"),
  RandomDrop: ext("azar", { funcion: (c) => c.function }),
  Swing: ext("swing"),
  Euclid: ext("euclides"),
  MovingFilter: ext("filtro_mov", { param: (c) => (c.param === "hpf" ? "hpf" : undefined) }),
  ScaleOctave: ext("notas"),
  ChordType: ext("acordes"),
  MixStrips: () => ({ tipo: "mezcla" }),
  TrackCard: (c) => ({ tipo: "tarjeta", pista: c.track, foco: c.focus || "" }),
  MixCard: (c) => ({ tipo: "tarjeta_mezcla", pista: c.track, foco: c.focus || undefined }),
  SongCard: (c) => ({ tipo: "tarjeta", pista: "cancion", foco: c.focus || "" }),
};

// Composiciones del catálogo básico: Column[Slider | ChoicePicker, Text?]
function fromColumn(col, s) {
  const kids = (col.children || []).map((id) => s.comps[id]).filter(Boolean);
  const main = kids[0];
  const explica = textOf((kids.find((k) => k.component === "Text") || {}).text);
  if (!main) return null;
  const etiqueta = textOf(main.label);
  const path = main.value && main.value.path;
  if (main.component === "Slider" && path === "/bpm") return { tipo: "bpm", min: main.min, max: main.max, etiqueta };
  if (main.component === "Slider") {
    const param = String(path || "").split("/").pop(), P = PARAMS[param];
    return { tipo: "deslizador", pista: trackFrom(path), param, min: main.min, max: main.max, paso: P ? P.step : undefined, valor: getPath(s.data, path) ?? null, etiqueta, explica };
  }
  if (main.component === "ChoicePicker") {
    const leaf = String(path || "").split("/").pop();
    const que = leaf === "sonido" ? "sonido" : "param";
    return { tipo: "selector", pista: trackFrom(path), que, param: que === "param" ? leaf : undefined, opciones: (main.options || []).map((o) => o.value), etiqueta, explica };
  }
  return null;
}

// Mensajes A2UI -> lista de fichas (mismo orden y mismo índice que los controles guardados en el chat)
export function a2uiToControls(messages) {
  const s = readSurface(messages);
  return s.root.map((id) => {
    const c = s.comps[id];
    if (!c) return { tipo: "__texto", texto: "" };
    if (c.component === "Column") return fromColumn(c, s) || { tipo: "__texto", texto: "" };
    const f = FROM_A2UI[c.component];
    if (f) return f(c, s);
    return { tipo: "__texto", texto: textOf(c.fallback || c.text) };   // componente que este renderer no conoce
  });
}

// ------------------------------------------------------------------ pedir A2UI al servidor (con caché) y pintar
const cache = new Map();   // JSON de los controles -> mensajes A2UI | null (sin servidor: se pinta directo)
const queue = new Map();
let timer = null, onReady = () => {}, songOf = () => ({}), langOf = () => "es";
const keyOf = (controles) => JSON.stringify(controles);

export function configure(opts) { onReady = opts.onReady || onReady; songOf = opts.song || songOf; langOf = opts.lang || langOf; }

async function flush() {
  timer = null;
  const batch = [...queue.entries()];
  queue.clear();
  if (!batch.length) return;
  try {
    const r = await fetch("/api/a2ui", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ batch: batch.map(([, c]) => c), song: songOf(), lang: langOf() }) });
    if (!r.ok) throw new Error(String(r.status));
    const d = await r.json();
    batch.forEach(([k], i) => cache.set(k, (d.surfaces && d.surfaces[i] && d.surfaces[i].length) ? d.surfaces[i] : null));
  } catch { batch.forEach(([k]) => cache.set(k, null)); }
  onReady();
}

// Pide (si hace falta) y espera los mensajes A2UI de unos controles: se llama antes de meter un mensaje nuevo en el chat
export async function prefetch(controles) {
  if (!controles || !controles.length || cache.has(keyOf(controles))) return;
  queue.set(keyOf(controles), controles);
  clearTimeout(timer);
  await flush();
}

// Mismo resultado que controlsHTML(controles, state, mi), pasando por A2UI
export function renderControls(controles, state, mi) {
  const k = keyOf(controles);
  if (!cache.has(k)) {
    queue.set(k, controles);
    if (!timer) timer = setTimeout(flush, 0);
    return `<div class="ctl-panel" data-m="${Number(mi)}" data-pending="1"><div class="ctl off">…</div></div>`;
  }
  const msgs = cache.get(k);
  return controlsHTML(msgs ? a2uiToControls(msgs) : controles, state, mi);
}
export const forgetA2UI = () => cache.clear();
