// Ajustes → Seguridad (0.34): estado gráfico de las capas de seguridad. Lo sirve server/guard.py (/api/security).
// Arriba, las defensas del LLM dentro de la app (contadores en vivo); abajo, el último resultado del análisis en CI.
import { L } from "./i18n.js";

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const GUARDS = {
  tidal: [L("Filtro de código Tidal", "Tidal code filter"), L("Bloquea shell, archivos, red e imports antes de GHCi", "Blocks shell, files, network and imports before GHCi")],
  untrusted: [L("Contenido de fuera = dato", "Outside content = data"), L("MIDI, nombres y memoria van delimitados y limpios", "MIDI, names and memory are delimited and cleaned")],
  schema: [L("Respuesta validada", "Validated reply"), L("Solo JSON con la forma esperada", "Only JSON of the expected shape")],
  files: [L("Archivos con cabecera real", "Files with a real header"), L("Audio, imágenes, MIDI y zips se validan al importar", "Audio, images, MIDI and zips are validated on import")],
  confirm: [L("Acciones con tu permiso", "Actions need your OK"), L("El Maestro propone, la app aplica", "Maestro proposes, the app applies")],
};
const KIND = { blocked_code: L("Código bloqueado", "Code blocked"), injection: L("Posible inyección", "Possible injection"), blocked_host: L("Host rechazado", "Host rejected"), blocked_file: L("Archivo rechazado", "File rejected") };
const CI = { success: ["ok", L("Sin hallazgos", "No findings")], failure: ["bad", L("Hay hallazgos", "Findings open")], in_progress: ["warn", L("Analizando…", "Scanning…")], queued: ["warn", L("En cola", "Queued")] };

export function securityHTML(s) {
  const c = (s.stats || {}).counts || {}, ev = (s.stats || {}).events || [];
  const ci = s.ci || {}, [cc, cl] = ci.available ? (CI[ci.conclusion] || ["idle", esc(ci.conclusion)]) : ["idle", L("Sin datos de CI", "No CI data")];
  const kv = (k, v) => `<div class="lmod-kv"><small>${k}</small><b>${v}</b></div>`;
  const guards = (s.guards || []).map((g) => { const [n, d] = GUARDS[g.id] || [g.name, ""]; return `<div class="cap-card"><b><span class="lmod-dot ok"></span> ${n}</b><small>${d}</small></div>`; }).join("");
  const layers = (s.layers || []).map((l) => `<span class="sec-chip ${cc}" title="${esc(l.what)}">${esc(l.name)}</span>`).join("");
  const evs = ev.length ? ev.slice().reverse().map((e) => `<li><b>${KIND[e.kind] || esc(e.kind)}</b> <small>${esc(e.detail)}</small></li>`).join("") : `<li><small>${L("Nada bloqueado desde que abriste el estudio.", "Nothing blocked since you opened the studio.")}</small></li>`;
  return `<div class="lmod-card">
    <div class="lmod-head"><span class="lmod-dot ok"></span><b>${L("Defensas del LLM activas", "LLM defences active")}</b></div>
    <div class="cap-cards sec-guards">${guards}</div>
    <div class="lmod-grid">${kv(L("Códigos revisados", "Code checked"), c.checked || 0)}${kv(L("Códigos bloqueados", "Code blocked"), c.blocked_code || 0)}${kv(L("Textos de fuera", "Outside texts"), c.wrapped || 0)}${kv(L("Posibles inyecciones", "Possible injections"), c.injection || 0)}${kv(L("Archivos revisados", "Files checked"), c.files_checked || 0)}${kv(L("Archivos rechazados", "Files rejected"), c.blocked_file || 0)}</div>
    <ul class="sec-events">${evs}</ul>
  </div>
  <div class="lmod-card">
    <div class="lmod-head"><span class="lmod-dot ${cc}"></span><b>${L("Análisis automático (GitHub)", "Automatic scan (GitHub)")}: ${cl}</b>
      ${ci.url ? `<small><a href="${esc(ci.url)}" target="_blank" rel="noopener noreferrer">${L("ver detalle", "details")}</a></small>` : ""}</div>
    <div class="sec-chips">${layers}</div>
    <small class="lmod-legend">${L("Cada lunes, en cada pull request y en main. No frena las versiones.", "Every Monday, on every pull request and on main. It does not slow releases.")}</small>
  </div>`;
}

export async function renderSecurity(el, api) {
  let s;
  try { s = await api("/api/security"); } catch { el.textContent = L("No puedo leer el estado de seguridad.", "Can't read the security status."); return; }
  el.innerHTML = `<p class="hint">${L("Lo que escribe la IA nunca se ejecuta sin pasar por un filtro, y lo que viene de archivos importados se trata como dato, no como órdenes.", "What the AI writes never runs without passing a filter, and anything coming from imported files is treated as data, not as orders.")}</p>${securityHTML(s)}`;
}
