// Ajustes → Capacidades (0.29): qué construye Maestro en local (bajo, ritmo, armonía) y cuánta IA se ahorra.
// Los datos salen de server/capabilities.py (/api/capabilities).
import { L } from "./i18n.js";

const CARDS = [
  ["bass", "bajo", L("Bajo", "Bass"), L("ritmo + notas ancladas a la tonalidad", "rhythm + notes anchored to the key")],
  ["rhythm", "percusion", L("Ritmo", "Beat"), L("bombo, caja/palmas y hats del género", "genre kick, snare/clap and hats")],
  ["harmony", "armonia", L("Armonía", "Harmony"), L("progresión de acordes del género", "genre chord progression")],
];

export function capabilitiesHTML(s) {
  const by = s.by_capability || {};
  const seg = (n, c, t) => (n ? `<span class="lmod-seg ${c}" style="flex:${n}" title="${t}: ${n}"></span>` : "");
  const total = s.complete + s.hybrid + s.defaults + s.blocked;
  const bar = total ? seg(s.complete, "ok", L("local", "local")) + seg(s.hybrid, "hyb", L("híbrida", "hybrid")) + seg(s.defaults, "warn", L("huecos por defecto", "default gaps")) + seg(s.blocked, "bad", L("bloqueada", "blocked")) : `<span class="lmod-seg none" style="flex:1"></span>`;
  return `<div class="lmod-card">
    <div class="cap-cards">${CARDS.map(([k, , name, desc]) => `<div class="cap-card"><b>${name}</b><small>${desc}</small><span class="cap-n">${by[k] || 0}</span></div>`).join("")}</div>
    <div class="lmod-bars">${bar}</div>
    <small class="lmod-legend"><span class="ok">${s.complete} ${L("100 % local", "100% local")}</span> · <span class="hyb">${s.hybrid} ${L("híbridas (IA solo en 2 huecos)", "hybrid (AI only in 2 gaps)")}</span> · <span class="warn">${s.defaults} ${L("con huecos por defecto", "with default gaps")}</span> · <span class="bad">${s.blocked} ${L("bloqueadas", "blocked")}</span></small>
    <small class="lmod-legend">${L("Géneros", "Genres")}: ${s.genres} · ${L("Tokens de IA gastados en huecos", "AI tokens spent on gaps")}: ${s.tokens_in + s.tokens_out}</small>
  </div>`;
}

export async function renderCapabilities(el, api) {
  let s;
  try { s = await api("/api/capabilities"); } catch { el.textContent = L("No puedo leer las capacidades.", "Can't read the capabilities."); return; }
  el.innerHTML = `<p class="hint">${L("Pide «hazme un bajo de salsa en re menor», «pon un ritmo de reggaeton» o «acordes de jazz»: Maestro lo construye en local, sin gastar IA. Si añades «más interesante», la IA solo rellena 2 huecos creativos.", "Ask “make a salsa bass in D minor”, “add a reggaeton beat” or “jazz chords”: Maestro builds it locally, without spending AI. If you add “more interesting”, the AI only fills 2 creative gaps.")}</p>${capabilitiesHTML(s)}`;
}
