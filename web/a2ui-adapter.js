import { controlsHTML, PARAMS } from "./controls.js";
import { variantsHTML } from "./variants.js";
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

// ------------------------------------------------------------------ opciones A/B («variantes») y sugerencias: también por A2UI (0.38)
// El servidor las traduce a una Card por opción/idea (server/components.py variants_to_a2ui / ideas_to_a2ui) y los TEXTOS salen
// de ahí; el resto (código, A/B, volumen, ciego) lo pinta variants.js como siempre, así que el aspecto es idéntico.
// Si el servidor no contesta (o no hay caché todavía), se pinta directo con los textos del chat: nunca queda un hueco.
const kcache = new Map(), kasked = new Set();
function askKind(kind, items) {
  const key = `${kind}:${JSON.stringify(items)}`;
  if (kcache.has(key) || kasked.has(key)) return kcache.get(key);
  kasked.add(key);
  fetch("/api/a2ui", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ kind, batch: [items], lang: langOf() }) })
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
    .then((d) => kcache.set(key, (d.surfaces && d.surfaces[0] && d.surfaces[0].length) ? d.surfaces[0] : null))
    .catch(() => kcache.set(key, null));
  return undefined;
}
// Cards del catálogo básico -> lista de {textos}: Card > Column > [Text...]
function cardTexts(messages) {
  const s = readSurface(messages);
  return s.root.map((id) => {
    const card = s.comps[id], col = card && s.comps[card.child];
    return ((col && col.children) || []).map((c) => s.comps[c]).filter((c) => c && c.component === "Text").map((c) => textOf(c.text));
  });
}
export const a2uiToVariants = (messages) => cardTexts(messages).map(([titulo, descripcion]) => ({ titulo, descripcion }));
export const a2uiToIdeas = (messages) => cardTexts(messages).map(([titulo, porque, concepto]) => ({ titulo, porque, concepto }));

export function renderVariants(m, mi, a, diffHTML, vol) {
  const items = m.variantes.map((v) => ({ titulo: v.titulo, descripcion: v.descripcion || "" }));
  const msgs = askKind("variantes", items), ui = msgs ? a2uiToVariants(msgs) : [];
  const mm = ui.length === m.variantes.length ? { ...m, variantes: m.variantes.map((v, k) => ({ ...v, titulo: ui[k].titulo, descripcion: ui[k].descripcion })) } : m;
  return variantsHTML(mm, mi, a, diffHTML, vol);
}
export function ideaTexts(ideas) {
  const items = ideas.map((i) => ({ titulo: i.titulo, porque: i.porque || "", concepto: i.concepto || "" }));
  const msgs = items.length ? askKind("sugerencias", items) : null, ui = msgs ? a2uiToIdeas(msgs) : [];
  return ui.length === ideas.length ? ideas.map((i, k) => ({ ...i, titulo: ui[k].titulo, porque: ui[k].porque, concepto: ui[k].concepto })) : ideas;
}
