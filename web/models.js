// Ajustes → Modelos por rol (0.38 [A0] Paridad entre proveedores): qué modelo atiende cada rol (Maestro y los motores de la
// red de agentes) con el proveedor actual, y la ventana de contexto que usa el constructor de prompts. Lo sirve
// server/providers.py (/api/models); se guarda en config.json → models.
import { info } from "./infotip.js";
import { L } from "./i18n.js";

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const ROLE = { maestro: L("Maestro (tu modelo)", "Maestro (your model)"), haiku: L("Rápido · Haiku", "Fast · Haiku"), sonnet: L("Equilibrado · Sonnet", "Balanced · Sonnet"), opus: L("Máximo · Opus", "Maximum · Opus") };
const KIND = { claudecode: "Claude Code", anthropic: "Anthropic API", openai: L("API compatible con OpenAI", "OpenAI-compatible API"), local: L("Modelo local", "Local model") };
const SRC = { custom: L("elegido", "custom"), default: L("de serie", "default"), main: L("tu modelo", "your model") };
const k = (n) => (n >= 1e6 ? `${n / 1e6}M` : n >= 1000 ? `${Math.round(n / 1000)}K` : String(n));

export function modelsHTML(t) {
  if (!t) return "";
  const out = Math.min(t.max_tokens, t.context_window), inp = Math.max(0, t.context_window - out);
  const rows = t.roles.map((r) => `<tr><td>${ROLE[r.role] || esc(r.role)}</td>
      <td><input class="md-in" data-role="${r.role}" value="${esc(r.source === "custom" ? r.model : "")}" placeholder="${esc(r.model || "—")}" spellcheck="false" autocomplete="off"></td>
      <td><span class="md-src ${r.source}">${SRC[r.source]}</span></td></tr>`).join("");
  return `<div class="md-card">
    <div class="md-head"><b>${esc(KIND[t.kind] || t.provider)}</b>
      <span class="md-pill">${L("ventana", "window")} ${k(t.context_window)}</span><span class="md-pill">${L("salida", "output")} ${k(t.max_tokens)}</span>
      <span class="md-pill">${L("reintentos HTTP", "HTTP retries")} ${t.attempts - 1}</span><span class="md-pill">${L("reparaciones JSON", "JSON repairs")} ${t.repairs}</span>
      <span class="md-pill ${t.structured === "off" ? "off" : "on"}">${L("JSON estructurado", "Structured JSON")} ${t.structured === "off" ? L("no", "off") : L("sí", "on")}</span></div>
    <div class="md-bar" title="${L("Ventana de contexto: entrada (instrucciones, skills, estado, historial) y salida", "Context window: input (instructions, skills, state, history) and output")}">
      <i class="in" style="flex:${inp}"></i><i class="out" style="flex:${out}"></i></div>
    <table class="md-table"><thead><tr><th>${L("Rol", "Role")}</th><th>${L("Modelo (vacío = de serie)", "Model (empty = default)")}</th><th></th></tr></thead><tbody>${rows}</tbody></table>
    <div class="md-opts"><label>${L("Ventana de contexto (tokens, 0 = de serie)", "Context window (tokens, 0 = default)")} <input id="md-ctx" type="number" min="0" step="1024" value="${t.custom_window || 0}"></label></div>
    <p class="hint">${L("Si el prompt no cabe en la ventana, Maestro recorta primero las skills, luego el estado de la sesión y el historial; las instrucciones y tu mensaje no se tocan.",
      "If the prompt doesn't fit the window, Maestro trims the skills first, then the session state and history; the instructions and your message are never touched.")}</p>
  </div>`;
}

export async function renderModels(el, api) {
  let d;
  try { d = await api("/api/models"); } catch { el.textContent = L("No puedo leer los modelos.", "Can't read the models."); return; }
  const paint = () => { el.innerHTML = modelsHTML(d.current); };
  const save = async (body) => {
    try { await api("/api/config", { models: { [d.current.provider]: body } }); d = await api("/api/models"); paint(); } catch { /* se queda como estaba */ }
  };
  paint();
  el.onchange = (e) => {
    const t = e.target;
    if (t.classList.contains("md-in")) return save({ roles: { [t.dataset.role]: t.value.trim() } });
    if (t.id === "md-ctx") return save({ context_window: Number(t.value) || 0 });
  };
}
