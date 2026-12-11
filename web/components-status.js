import { L } from "./i18n.js";
// Vista plana del registro de componentes y acciones (Ajustes › Agentes): qué sabe pintar Maestro, qué acciones hay y
// cuántas veces el servidor tuvo que pedir una corrección o enseñar un control como texto. Datos: GET /api/components.
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const KIND = () => ({ control: L("control", "control"), card: L("tarjeta", "card"), reply: L("respuesta", "reply") });

export function componentsStatusHTML(d) {
  const st = d.stats || {}, kinds = KIND();
  const failed = Object.entries(st.by_type || {}).map(([k, v]) => `<code>${esc(k)}</code> ${v.repairs || 0}/${v.fallbacks || 0}`).join(" · ");
  const comps = (d.components || []).map((c) => `<div class="cmp-row${c.available ? "" : " off"}"><code>${esc(c.name)}</code><span>${esc(kinds[c.kind] || c.kind)}</span>
    <span>${esc(c.renderer)}</span><span>${c.a2ui ? esc(c.a2ui) : "·"}</span><span>${c.in_prompt ? "✓" : c.available ? "·" : esc(L("reservado", "reserved"))}</span></div>`).join("");
  const acts = (d.actions || []).map((a) => `<div class="cmp-row"><code>${esc(a.name)}</code><span>${esc(a.kind)}</span>
    <span>${a.undoable ? L("deshacer", "undo") : "·"}</span><span>${a.needs_confirm ? L("confirmar", "confirm") : "·"}</span></div>`).join("");
  return `<div class="cmp-stats"><b>${st.repairs || 0}</b> ${L("correcciones pedidas a la IA", "fixes asked from the AI")} (<b>${st.repairs_ok || 0}</b> ${L("resueltas", "solved")})
      · <b>${st.fallbacks || 0}</b> ${L("controles enseñados como texto", "controls shown as text")}${failed ? ` <small>${failed}</small>` : ""}</div>
    <h4 class="cmp-h">${L("Componentes", "Components")} (${(d.components || []).length}) <small>A2UI ${esc((d.a2ui || {}).version || "")}</small></h4>
    <div class="cmp-grid"><div class="cmp-row cmp-head"><span>${L("nombre", "name")}</span><span>${L("tipo", "kind")}</span><span>${L("pintor", "renderer")}</span><span>A2UI</span><span>prompt</span></div>${comps}</div>
    <h4 class="cmp-h">${L("Acciones", "Actions")} (${(d.actions || []).length})</h4>
    <div class="cmp-grid cmp-acts"><div class="cmp-row cmp-head"><span>${L("nombre", "name")}</span><span>${L("clase", "class")}</span><span>${L("deshacer", "undo")}</span><span>${L("confirmar", "confirm")}</span></div>${acts}</div>`;
}

export async function renderComponentsStatus(el, api) {
  if (!el) return;
  try { el.innerHTML = componentsStatusHTML(await api("/api/components")); } catch { el.textContent = L("No puedo leer el registro de componentes.", "Can't read the component registry."); }
}
