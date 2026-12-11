import { L } from "./i18n.js";
// Historial de la canción para volver atrás (rollback): deshacer, rehacer y saltar a cualquier versión.
// Guarda fotos de la canción (BPM, pistas, mezcla), no del chat. Se guarda por proyecto en el navegador.

const KEY = "tidal-studio-history-v1";
let MAX = 80; // Ajustes → Límites → Pasos de deshacer
export function setUndoSteps(n) { const v = Math.round(+n); if (v >= 10 && v <= 1000) MAX = v; }
let H = { projectId: null, list: [], idx: -1 };
let timer = null, paused = false;

export const songOf = (state) => JSON.stringify({
  bpm: state.bpm, master: state.master || null, name: state.name || "",
  tracks: state.tracks.map((t) => ({ id: t.id, name: t.name, kind: t.kind, code: t.code, muted: !!t.muted, solo: !!t.solo, mix: t.mix || null })),
});

function persist() { try { localStorage.setItem(KEY, JSON.stringify(H)); } catch { /* sin espacio: solo en memoria */ } }
export function initHistory(state) {
  try { const h = JSON.parse(localStorage.getItem(KEY) || "null"); if (h && h.projectId === state.projectId && Array.isArray(h.list)) H = h; } catch { /* nada */ }
  if (H.projectId !== state.projectId) H = { projectId: state.projectId, list: [], idx: -1 };
  const now = songOf(state);
  if (!H.list.length || H.list[H.idx]?.song !== now) push(now, L("Estado al abrir", "State when opened"));
}
function push(song, label) {
  H.list = H.list.slice(0, H.idx + 1);
  H.list.push({ song, label, at: clock() });
  if (H.list.length > MAX) H.list = H.list.slice(-MAX);
  H.idx = H.list.length - 1;
  persist();
}

// Qué ha cambiado entre dos fotos, en pocas palabras
export function describe(prevS, nextS) {
  const a = JSON.parse(prevS), b = JSON.parse(nextS);
  const out = [];
  if (a.bpm !== b.bpm) out.push(`${a.bpm} → ${b.bpm} BPM`);
  const A = Object.fromEntries(a.tracks.map((t) => [t.id, t]));
  const B = Object.fromEntries(b.tracks.map((t) => [t.id, t]));
  for (const t of b.tracks) {
    const o = A[t.id];
    if (!o) { out.push(L(`nueva ${t.id} ${t.name}`, `new ${t.id} ${t.name}`)); continue; }
    if (o.code !== t.code) out.push(L(`${t.id} ${t.name}: código`, `${t.id} ${t.name}: code`));
    if (JSON.stringify(o.mix) !== JSON.stringify(t.mix)) out.push(L(`${t.id}: mezcla`, `${t.id}: mix`));
    if (o.muted !== t.muted) out.push(t.muted ? L(`${t.id} silenciada`, `${t.id} muted`) : L(`${t.id} activada`, `${t.id} unmuted`));
    if (o.solo !== t.solo) out.push(`${t.id} solo`);
    if (o.name !== t.name && o.code === t.code) out.push(L(`${t.id} renombrada`, `${t.id} renamed`));
  }
  for (const t of a.tracks) if (!B[t.id]) out.push(L(`borrada ${t.id} ${t.name}`, `deleted ${t.id} ${t.name}`));
  if (JSON.stringify(a.master) !== JSON.stringify(b.master)) out.push(L("mezcla general", "master mix"));
  if (a.name !== b.name && !out.length) out.push(L("nombre", "name"));
  return out.slice(0, 3).join(" · ") + (out.length > 3 ? " …" : "") || L("cambio", "change");
}

// Agrupar por tarjeta: los toques del usuario sobre UNA tarjeta de Maestro (varias piezas, arrastres rápidos con pausas
// de menos de GROUP_MS) forman UN solo paso de historial. groupNext(clave) marca el siguiente record(); sin marca, un
// record() normal corta el grupo.
export const GROUP_MS = 4000;
let nextGroup = null, pendingGroup = null;
export function groupNext(key) { nextGroup = key || null; }
let clock = () => Date.now();
export function setClock(fn) { clock = fn; }   // solo para las pruebas

function commit(state, onChange) {
  timer = null;
  if (H.projectId !== state.projectId) { H = { projectId: state.projectId, list: [], idx: -1 }; }
  const now = songOf(state), cur = H.list[H.idx], g = pendingGroup;
  pendingGroup = null;
  if (cur && cur.song === now) return;
  if (g && cur && cur.g === g && H.idx > 0 && H.idx === H.list.length - 1 && clock() - cur.at < GROUP_MS) {
    // misma tarjeta, seguido: se reescribe el paso actual en vez de añadir otro
    cur.song = now; cur.at = clock(); cur.label = describe(H.list[H.idx - 1].song, now);
    persist();
  } else {
    push(now, cur ? describe(cur.song, now) : L("Inicio", "Start"));
    if (g) { H.list[H.idx].g = g; persist(); }
  }
  if (onChange) onChange();
}

// Llamar cada vez que se guarda: agrupa los cambios rápidos (mover un deslizador) en una sola entrada
export function record(state, onChange) {
  if (paused) return;
  clearTimeout(timer);
  pendingGroup = nextGroup; nextGroup = null;
  timer = setTimeout(() => commit(state, onChange), 700);
}
export function flushPending(state) { if (timer) { clearTimeout(timer); commit(state, null); } }

export const canUndo = () => H.idx > 0 || !!timer;
export const canRedo = () => H.idx < H.list.length - 1;
export const entries = () => H.list.map((e, i) => ({ ...e, i, current: i === H.idx, undoable: isUndoable(e) }));
// Devuelve la foto a la que hay que volver (o null)
// 0.38: un paso de una versión más nueva (kind desconocido, o foto ilegible) no se puede deshacer: se avisa y no se mueve nada
const KINDS = new Set(["song"]);
let notice = "";
export const isUndoable = (e) => !!e && (!e.kind || KINDS.has(e.kind));
export const takeNotice = () => { const n = notice; notice = ""; return n; };
export function go(i) {
  if (i < 0 || i >= H.list.length) return null;
  let snap = null;
  if (isUndoable(H.list[i])) { try { snap = JSON.parse(H.list[i].song); } catch { snap = null; } }
  if (!snap || !Array.isArray(snap.tracks)) {
    notice = L("Ese paso viene de otra versión de la app y no se puede deshacer.", "That step comes from another version of the app and can't be undone.");
    return null;
  }
  H.idx = i; persist();
  return snap;
}
export function undo(state) { flushPending(state); return canUndo() ? go(H.idx - 1) : null; }
export function redo(state) { flushPending(state); return canRedo() ? go(H.idx + 1) : null; }
export function withoutRecording(fn) { paused = true; try { fn(); } finally { paused = false; } }
export function resetHistory(state) { H = { projectId: state.projectId, list: [], idx: -1 }; push(songOf(state), L("Inicio", "Start")); }

// Pestañas: cada canción abierta conserva su propio historial al cambiar de pestaña
export function stashHistory(state) { flushPending(state); return H.projectId === state.projectId ? JSON.parse(JSON.stringify(H)) : null; }
export function restoreHistory(state, h) {
  clearTimeout(timer); timer = null;
  if (h && h.projectId === state.projectId && Array.isArray(h.list)) { H = h; persist(); } else { H = { projectId: null, list: [], idx: -1 }; initHistory(state); }
}
