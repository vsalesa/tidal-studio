import { L } from "./i18n.js";
import { getParam } from "./controls.js";
import { mixOf, masterOf, dbText, VOL_MIN, VOL_MAX, EQ_MIN, EQ_MAX, BANDS } from "./mixer.js";
import { trackLoudness, sumDb, meterFrac, spectrumEstimate, eqResponse } from "./loudness.js";
// Tarjeta de mezcla dinámica (0.38, componente `tarjeta_mezcla` -> MixCard en A2UI): Maestro la pone cuando el alumno habla
// del nivel o del tono de UNA pista (o del master). Volumen con medidor, EQ de 3 bandas con su curva, espectro ESTIMADO
// (el real, en vivo, llega en 0.43), corte de graves (# hpf del código de la pista), Solo, A/B contra el antes, Mantener y
// Deshacer. Los valores NO se guardan en la tarjeta: se leen y se escriben en la canción (los mismos que Mezcla, Bloques
// y Código), por eso cada cambio pasa por runAction("mix.set" | "track.set_param") y la tarjeta se repinta desde el estado.

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
export const isMasterCard = (c) => c.pista === "master" || c.pista === "cancion" || c.pista === "song";
export const CUT_HZ = [30, 35, 50, 80, 120, 200];
const sgn = (v) => `${v > 0 ? "+" : ""}${v}`;
const W = 300, H = 84, F0 = 40, F1 = 12000;
const fx = (f) => (Math.log(f / F0) / Math.log(F1 / F0)) * W;
const dy = (db) => H / 2 - (Math.max(-24, Math.min(24, db)) / 24) * (H / 2 - 4);

// Lo que la tarjeta lee de la canción
export function mixCardModel(c, state, m) {
  const master = isMasterCard(c);
  const t = master ? null : state.tracks.find((x) => x.id === c.pista);
  const mix = master ? masterOf(state) : mixOf(t);
  const code = t ? t.code : "";
  const cut = t ? getParam(code, "hpf") : null;
  const snap = m && m.snap;
  const was = !snap ? null : master ? ("master" in snap ? { vol: 0, low: 0, mid: 0, high: 0, ...(snap.master || {}) } : null)
    : (snap.mix && c.pista in snap.mix ? { vol: 0, low: 0, mid: 0, high: 0, ...(snap.mix[c.pista] || {}) } : null);
  // «tocada»: cualquier cambio hecho desde la tarjeta (mezcla, corte de graves, código) deja huella en m.snap
  const touched = !!snap && (master ? "master" in snap : (snap.mix && c.pista in snap.mix) || (snap.tracks && c.pista in snap.tracks));
  const others = state.tracks.filter((x) => x.id !== (t && t.id));
  const level = master ? sumDb(state.tracks.filter((x) => !x.muted).map((x) => trackLoudness(x.code, mixOf(x).vol + mix.vol)))
    : trackLoudness(code, mix.vol + ((state.master && state.master.vol) || 0));
  return { master, t, mix, was, touched, level, code, cut: typeof cut === "number" ? cut : 0, solo: !!(t && t.solo), kept: !!(m && m.mixKept),
    ab: !!(m && m.mixAB), others: others.length };
}

// Curva del EQ + espectro estimado (SVG; se redibuja al mover)
export function curveSVG(code, mix) {
  const pts = [];
  for (let i = 0; i <= 60; i++) { const f = F0 * Math.pow(F1 / F0, i / 60); pts.push([fx(f), dy(eqResponse(mix, f))]); }
  const sp = spectrumEstimate(code, mix, 24);
  const base = H - 2;
  const spec = sp.map((v, i) => `${(i / 23) * W},${Math.max(4, Math.min(base, base - (v + 34) * 1.5))}`);
  const grid = [100, 1000, 10000].map((f) => `<line x1="${fx(f)}" x2="${fx(f)}" y1="0" y2="${H}" class="mc-grid"/><text x="${fx(f) + 2}" y="${H - 3}" class="mc-hz">${f >= 1000 ? f / 1000 + "k" : f}</text>`).join("");
  return `<svg class="mc-curve" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="${esc(L("Curva del ecualizador", "EQ curve"))}">
    ${grid}<line x1="0" x2="${W}" y1="${dy(0)}" y2="${dy(0)}" class="mc-zero"/>
    <polygon class="mc-spec" points="0,${base} ${spec.join(" ")} ${W},${base}"/>
    <polyline class="mc-eq" points="${pts.map((p) => p.map((x) => x.toFixed(1)).join(",")).join(" ")}"/>
    ${BANDS.slice().reverse().map(([b]) => `<circle class="mc-dot" cx="${fx({ low: 200, mid: 1000, high: 4000 }[b])}" cy="${dy(mix[b])}" r="3.2"/>`).join("")}</svg>`;
}
// Medidor estimado: 12 rayitas
export function meterHTML(db) {
  const on = Math.round(meterFrac(db) * 12);
  return `<div class="mc-meter" title="${esc(L("Nivel estimado (gain, sonido y mezcla). El medidor real llega en 0.43.", "Estimated level (gain, sound and mix). The real meter arrives in 0.43."))}">${Array.from({ length: 12 }, (_, i) => `<i class="${i < on ? (i > 9 ? "hot" : i > 7 ? "mid" : "on") : ""}"></i>`).join("")}</div>`;
}
const slider = (b, min, max, v, out, extra = "") => `<input type="range" data-mx="${b}" min="${min}" max="${max}" step="0.5" value="${v}" ${extra}><output>${out}</output>`;

export function mixCardHTML(c, state, ci, m) {
  const k = mixCardModel(c, state, m);
  if (!k.master && !k.t) return `<div class="ctl off">${L(`La pista ${esc(c.pista)} ya no existe.`, `Track ${esc(c.pista)} no longer exists.`)}</div>`;
  const id = k.master ? "master" : k.t.id;
  const B = { high: L("Agudos", "Highs"), mid: L("Medios", "Mids"), low: L("Graves", "Lows") };
  const Hz = { low: "< 200 Hz", mid: "200 Hz – 2 kHz", high: "> 2 kHz" };
  const hot = (f) => (c.foco === f ? " hot" : "");
  const wasTxt = k.was ? `<span class="mc-was" data-was>${L("antes", "was")} ${esc(dbText(k.was.vol))}</span>` : `<span class="mc-was" data-was></span>`;
  return `<div class="ctl card mixcard${k.kept ? " kept" : ""}" data-c="${ci}" data-t="${esc(id)}" data-id="${esc(id)}" data-mixcard="1">
    <div class="ctl-top"><b>${k.master ? L("Master · toda la canción", "Master · whole song") : esc(k.t.name)}</b>${k.master ? "" : `<span class="ctl-trk">${esc(k.t.id)}</span>`}<span class="mc-tag">${L("Tarjeta dinámica", "Dynamic card")}</span></div>
    <div class="card-sec${hot("vol")}"><h5>${L("Volumen", "Volume")}</h5>
      <div class="mc-vol"><div class="mc-fader"><input type="range" data-mx="vol" min="${VOL_MIN}" max="${VOL_MAX}" step="0.5" value="${k.mix.vol}" aria-label="${esc(L("Volumen", "Volume"))}"><output class="mc-db">${dbText(k.mix.vol)}</output></div>
        ${wasTxt}<span data-meter>${meterHTML(k.level)}</span></div></div>
    <div class="card-sec${hot("eq")}"><h5>${L("Ecualizador · 3 bandas", "EQ · 3 bands")} <small class="mc-est">${L("espectro estimado", "estimated spectrum")}</small></h5>
      <div data-curve>${curveSVG(k.code, k.mix)}</div>
      <div class="mc-bands">${BANDS.slice().reverse().map(([b]) => `<label><span class="mc-bl">${B[b]}</span><span class="mc-bh">${Hz[b]}</span>${slider(b, EQ_MIN, EQ_MAX, k.mix[b], `${sgn(k.mix[b])} dB`)}</label>`).join("")}</div></div>
    ${k.master ? "" : `<div class="card-sec mc-cut${hot("corte")}"><label class="mc-sw"><input type="checkbox" data-mc="cut-on" ${k.cut > 0 ? "checked" : ""}> <b>${L("Corte de graves", "Low cut")}</b></label>
      <select data-mc="cut-hz" aria-label="${esc(L("Frecuencia del corte", "Cut frequency"))}">${CUT_HZ.map((f) => `<option value="${f}" ${(k.cut > 0 ? k.cut : 35) === f ? "selected" : ""}>${f} Hz</option>`).join("")}</select>
      <span class="hint" title="${esc(L("Escribe # hpf en el código de la pista", "Writes # hpf in the track's code"))}">${L("quita el retumbo", "removes sub rumble")}</span></div>`}
    <div class="mc-actions">
      ${k.master ? "" : `<button data-mc="solo" class="${k.solo ? "on" : ""}" aria-pressed="${k.solo}">${L("Solo", "Solo")}</button>`}
      <button data-mc="ab" class="${k.ab ? "on" : ""}" aria-pressed="${k.ab}" ${k.touched || k.ab ? "" : "disabled"} title="${esc(L("Alterna entre tu mezcla y cómo estaba antes", "Switch between your mix and how it was before"))}">${k.ab ? L("Sonando: antes", "Playing: before") : L("A/B con el antes", "A/B with before")}</button>
      <button data-mc="keep" class="primary" ${k.kept ? "disabled" : ""}>${k.kept ? L("Mantenida", "Kept") : L("Mantener", "Keep")}</button>
      <button data-mc="undo" ${k.touched || k.ab ? "" : "disabled"}>${L("Deshacer", "Undo")}</button></div>
    <p class="ctl-ex mc-note">${L("Suena en directo · mismos valores que la pestaña Mezcla", "Plays live · same values as the Mix tab")}</p></div>`;
}

// Repinta lo que depende de los valores (curva, medidor, «antes», salidas) sin tocar los controles que se están moviendo
export function mixCardLive(card, state, m) {
  const c = { pista: card.dataset.id };
  const k = mixCardModel(c, state, m);
  if (!k.master && !k.t) return;
  const set = (sel, html) => { const e = card.querySelector(sel); if (e) e.innerHTML = html; };
  set("[data-curve]", curveSVG(k.code, k.mix));
  set("[data-meter]", meterHTML(k.level));
  const was = card.querySelector("[data-was]");
  if (was) was.textContent = k.was ? `${L("antes", "was")} ${dbText(k.was.vol)}` : "";
  const ab = card.querySelector('[data-mc="ab"]'), un = card.querySelector('[data-mc="undo"]');
  if (ab) ab.disabled = !(k.touched || k.ab);
  if (un) un.disabled = !(k.touched || k.ab);
}
