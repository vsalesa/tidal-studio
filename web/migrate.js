import { L } from "./i18n.js";
// Compatibilidad (0.38): formato `v` de canciones y mensajes, migración al abrir con aviso + Deshacer,
// y ayuda para migrar claves de localStorage. El servidor (server/migrate.py) hace el trabajo y guarda la copia.

export const FORMAT_V = 1;          // formato que escribe esta versión (0.38)
export const FORMAT_NAME = "0.38";

export const versionOf = (o) => (o && Number.isInteger(o.v) && o.v >= 0 ? o.v : 0);   // sin v = formato 0.37

// Texto del aviso a partir del informe del servidor (null = nada que contar)
export function noticeText(rep) {
  if (!rep) return null;
  if (rep.newer) return L("Esta canción se guardó con una versión más nueva de Tidal Studio: lo que no conozco se ignora, pero se conserva.", "This song was saved with a newer version of Tidal Studio: what I don't know is ignored, but kept.");
  if (rep.failed) return L("No he podido actualizar esta canción al formato nuevo. Se abre tal cual y no se ha tocado nada.", "I couldn't update this song to the new format. It opens as it was and nothing was changed.");
  if (!rep.migrated) return null;
  const bits = [];
  if (rep.tracks) bits.push(L(`${rep.tracks} pistas`, `${rep.tracks} tracks`));
  if (rep.messages) bits.push(L(`${rep.messages} mensajes del chat`, `${rep.messages} chat messages`));
  if (rep.rejected && rep.rejected.length) bits.push(L(`${rep.rejected.join(", ")} sin cambios (el sonido habría variado)`, `${rep.rejected.join(", ")} left as they were (the sound would have changed)`));
  return L(`Canción actualizada al formato ${rep.toName || FORMAT_NAME}: ${bits.join(", ") || "sin cambios de sonido"}. Copia guardada.`, `Song updated to ${rep.toName || FORMAT_NAME} format: ${bits.join(", ") || "no sound changes"}. Backup kept.`);
}

// Aviso plano y pequeño, con «Deshacer» si hay copia que restaurar. onUndo() se llama al pulsarlo.
export function showNotice(rep, onUndo, doc = document) {
  const text = noticeText(rep);
  if (!text) return null;
  const old = doc.getElementById("migrate-notice"); if (old) old.remove();
  const el = doc.createElement("div");
  el.id = "migrate-notice"; el.className = "migrate-notice"; el.setAttribute("role", "status");
  const span = doc.createElement("span"); span.textContent = text; el.appendChild(span);
  if (rep.backup && onUndo) {
    const b = doc.createElement("button"); b.type = "button"; b.textContent = L("Deshacer", "Undo");
    b.onclick = async () => { b.disabled = true; try { await onUndo(); el.remove(); } catch { b.disabled = false; } };
    el.appendChild(b);
  }
  const x = doc.createElement("button"); x.type = "button"; x.className = "mn-close"; x.textContent = "×"; x.title = L("Cerrar", "Close"); x.onclick = () => el.remove();
  el.appendChild(x);
  const tabs = doc.getElementById && doc.getElementById("doc-tabs");   // barra plana bajo las pestañas: empuja el contenido, no tapa ningún botón
  if (tabs && tabs.insertAdjacentElement) tabs.insertAdjacentElement("afterend", el); else doc.body.appendChild(el);
  return el;
}

// Proyecto del navegador -> formato actual (el servidor guarda la copia con el chat). Sin servidor: tal cual.
export async function migrateProject(api, data) {
  if (!data || versionOf(data) >= FORMAT_V) return { data, report: versionOf(data) > FORMAT_V ? { newer: true } : null };
  try {
    const r = await api("/api/songs/migrate", { project: data });
    return r && r.project ? { data: r.project, report: r.report } : { data, report: null };
  } catch { return { data, report: null }; }
}
export const undoProject = async (api, id) => (await api("/api/songs/migrate-undo", { id })).project;

// Claves de localStorage que cambian de nombre/forma: se crea la nueva a partir de la vieja y la vieja SE QUEDA hasta la versión siguiente.
// transform(textoViejo) -> textoNuevo (por defecto, igual). No pisa una clave nueva que ya exista. Devuelve true si migró.
export function migrateKey(oldKey, newKey, transform = (s) => s, store = globalThis.localStorage) {
  try {
    if (store.getItem(newKey) !== null) return false;
    const raw = store.getItem(oldKey);
    if (raw === null) return false;
    store.setItem(newKey, transform(raw));
    return true;
  } catch { return false; }
}
