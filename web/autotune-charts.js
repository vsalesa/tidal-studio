// Gráficos de Autotune sin dependencias: sparklines, tarjetas de salud y los cuatro gráficos pequeños con el eje de tiempo compartido.
// Funciones puras (devuelven texto SVG/HTML) para poder probarlas con node. Los colores salen de las variables del tema.
import { L, EN } from "./i18n.js";

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const num = (v) => typeof v === "number" && isFinite(v);

export function spark(vals, { w = 100, h = 22 } = {}) {
  const v = (vals || []).filter(num);
  if (v.length < 2) return "";
  const lo = Math.min(...v), hi = Math.max(...v), span = hi - lo || 1, p = 2;
  const pts = v.map((y, i) => `${(p + (i / (v.length - 1)) * (w - 2 * p)).toFixed(1)},${(h - p - ((y - lo) / span) * (h - 2 * p)).toFixed(1)}`);
  const last = pts[pts.length - 1].split(",");
  return `<svg class="at-sparksvg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="img" aria-label="trend"><polyline points="${pts.join(" ")}" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"/><circle cx="${last[0]}" cy="${last[1]}" r="2.2" fill="currentColor"/></svg>`;
}

// ---------------------------------------------------------------- tarjetas
const pct1 = (v) => (num(v) ? `${Math.round(v * 100)}%` : "—");
const fix2 = (v) => (num(v) ? v.toFixed(2) : "—");
const int0 = (v) => (num(v) ? String(Math.round(v)) : "—");
// Semáforo: ok / warn / bad / none según el valor y el cambio frente al periodo anterior
export function tilesModel(h) {
  const t = (h && h.tiles) || {}, tgt = h && num(h.goodput_target) ? h.goodput_target : 0.8;
  const d = (a) => (a && num(a.value) && num(a.prev) ? a.value - a.prev : null);
  const days = h ? h.days : 30;
  const prevTxt = L(`vs. ${days} d anteriores`, `vs prev. ${days}d`);
  const sign = (x, s) => (x > 0 ? "+" : x < 0 ? "−" : "") + s;
  const g = t.goodput || {}, a = t.acceptance || {}, k = t.tokens_per_accepted || {}, l = t.local_share || {};
  const gd = d(g), ad = d(a), kd = d(k), ld = d(l);
  const light = (ok, warn) => (ok === null ? "none" : ok ? "ok" : warn ? "warn" : "bad");
  const tgtLocal = l.target;
  return [
    { id: "goodput", label: "Goodput", value: pct1(g.value), light: num(g.value) ? light(g.value >= tgt, g.value >= tgt - 0.05) : "none",
      delta: gd === null ? "" : `${sign(gd, `${Math.abs(Math.round(gd * 100))} ${L("pts", "pts")}`)} ${prevTxt}`, tip: L(`Respuestas dentro del SLO (objetivo ${Math.round(tgt * 100)}%)`, `Answers within the SLO (target ${Math.round(tgt * 100)}%)`) },
    { id: "acceptance", label: L("Tasa de aceptación", "Acceptance rate"), value: fix2(a.value), light: num(a.value) ? light(a.value >= 0.9, a.value >= 0.8) : "none",
      delta: ad === null ? "" : `${sign(ad, Math.abs(ad).toFixed(2))} ${prevTxt}`, tip: L("Respuestas que no se deshicieron ni se quejaron", "Answers that were not undone or complained about") },
    { id: "tokens", label: L("Tokens por respuesta aceptada", "Tokens per accepted answer"), value: int0(k.value), light: kd === null ? "none" : light(kd <= 0, kd <= (k.prev || 1) * 0.1),
      delta: kd === null ? "" : `${sign(kd, `${Math.abs(Math.round((kd / (k.prev || 1)) * 100))}%`)} ${prevTxt}`, tip: L("Menos es mejor", "Lower is better") },
    { id: "local", label: L("Reparto local", "Local share"), value: pct1(l.value),
      light: num(l.value) && num(tgtLocal) ? light(l.value * 100 >= tgtLocal, l.value * 100 >= tgtLocal - 5) : num(l.value) ? "ok" : "none",
      delta: num(tgtLocal) ? `${L("objetivo", "target")} ${tgtLocal}%${num(l.value) && l.value * 100 >= tgtLocal ? " ✓" : ""}${ld === null ? "" : ` · ${sign(ld, `${Math.abs(Math.round(ld * 100))} ${L("pts", "pts")}`)}`}` : ld === null ? "" : `${sign(ld, `${Math.abs(Math.round(ld * 100))} ${L("pts", "pts")}`)} ${prevTxt}`,
      tip: L("Respuestas resueltas sin la IA remota, con el objetivo de la fase", "Answers solved without the remote AI, with the phase target") },
  ];
}
export function tilesHTML(h) {
  return `<div class="atm-tiles">${tilesModel(h).map((t) => `<div class="atm-tile" title="${esc(t.tip)}"><span class="atm-light atm-l-${t.light}" aria-hidden="true"></span><small>${esc(t.label)}</small><b>${esc(t.value)}</b><em>${esc(t.delta || "")}</em></div>`).join("")}</div>`;
}

// ---------------------------------------------------------------- autores de las marcas (color + guion: no depende solo del color)
export function authorKind(a) {
  a = String(a || "");
  if (a === "user") return "user";
  if (a === "undo" || a === "reset") return "undo";
  if (a === "migration") return "migr";
  return "auto";
}
export const AUTHOR_LABEL = () => ({ auto: "autotune", user: L("tú", "you"), undo: L("deshacer", "undo"), migr: L("migración", "migration") });
export const authorName = (a) => { const k = authorKind(a); return k === "auto" ? `autotune${a && /^R\d/.test(a) ? " " + a : ""}` : AUTHOR_LABEL()[k]; };

// ---------------------------------------------------------------- gráficos pequeños (small multiples)
const fmtDay = (t) => new Date(t * 1000).toLocaleDateString(EN ? "en-GB" : "es-ES", { day: "numeric", month: "short" });
function path(pts, X, Y, key) {
  let d = "", pen = false;
  for (const p of pts) {
    if (!num(p[key])) { pen = false; continue; }
    d += `${pen ? "L" : "M"}${X(p.ts).toFixed(1)},${Y(p[key]).toFixed(1)}`; pen = true;
  }
  return d;
}
function niceTicks(lo, hi, n = 3) {
  const span = hi - lo || 1, raw = span / n, mag = 10 ** Math.floor(Math.log10(raw)), f = raw / mag, step = (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * mag;
  const out = []; for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(+v.toFixed(6));
  return out;
}

/* h = respuesta de /api/autotune/health; opts: { mode: "tokens"|"p95", W, panelH, hover } -> { svg, model } */
export function chartsSVG(h, opts = {}) {
  const W = opts.W || 1064, ph = opts.panelH || 100, gap = 30, ml = 46, mr = 62, top = 4;
  const S = ((h && h.series) || []).filter((s) => num(s.ts));
  if (S.length < 2) return { svg: "", model: { empty: true } };
  const t0 = Math.min(...S.map((s) => s.ts)), t1 = Math.max(...S.map((s) => s.ts)), tspan = t1 - t0 || 1;
  const X = (t) => ml + ((t - t0) / tspan) * (W - ml - mr);
  const tgt = num(h.goodput_target) ? h.goodput_target : 0.8;
  const mode = opts.mode === "p95" ? "p95" : "tokens";
  const pts = S.map((s) => ({ ...s, p95s: num(s.total_p95) ? s.total_p95 / 1000 : null, remote_pct: num(s.remote_share) ? s.remote_share * 100 : null, g: num(s.goodput) ? s.goodput * 100 : null }));
  const panels = [
    { id: "goodput", title: L("Goodput % (discontinua: objetivo del SLO)", "Goodput % (dashed: SLO target)"), key: "g", fmt: (v) => `${Math.round(v)}%`, ref: [{ v: tgt * 100, label: `${L("objetivo", "target")} ${Math.round(tgt * 100)}%` }], pad: [0, 5] },
    { id: "acceptance", title: L("Tasa de aceptación (banda: intervalo del 95%)", "Acceptance rate (band: 95% interval)"), key: "acceptance", fmt: (v) => v.toFixed(2), band: ["acceptance_lo", "acceptance_hi"], pad: [0.02, 0.02] },
    mode === "tokens"
      ? { id: "tokens", title: L("Tokens por respuesta aceptada", "Tokens per accepted answer"), key: "tokens_per_accepted", fmt: (v) => String(Math.round(v)), pad: [10, 10] }
      : { id: "tokens", title: L("Tiempo total p95 (s)", "Total time p95 (s)"), key: "p95s", fmt: (v) => `${v.toFixed(1)} s`, pad: [0.5, 0.5] },
    { id: "remote", title: L("Dependencia remota: respuestas que necesitan la IA remota % (discontinua: objetivo de fase)", "Remote dependency: answers needing the remote AI % (dashed: phase target)"), key: "remote_pct", fmt: (v) => `${Math.round(v)}%`,
      ref: num(h.phase_target) ? [{ v: 100 - h.phase_target, label: L(`fase: local ${h.phase_target}%`, `phase: local ${h.phase_target}%`), step: true }] : [], pad: [3, 3] },
  ];
  const H = top + panels.length * (ph + gap) + 6;
  const out = [`<svg class="atm-svg" viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="${esc(L("Salud de Maestro en el tiempo", "Maestro health over time"))}">`];
  const geo = [];
  panels.forEach((p, i) => {
    const y0 = top + i * (ph + gap) + gap - 8, y1 = y0 + ph - 14;   // zona de trazado (deja sitio al título)
    const vals = pts.flatMap((s) => [s[p.key], ...(p.band ? [s[p.band[0]], s[p.band[1]]] : [])]).filter(num).concat((p.ref || []).map((r) => r.v));
    let lo = vals.length ? Math.min(...vals) : 0, hi = vals.length ? Math.max(...vals) : 1;
    lo -= p.pad[0]; hi += p.pad[1]; if (hi - lo < 1e-9) hi = lo + 1;
    const Y = (v) => y1 - ((v - lo) / (hi - lo)) * (y1 - y0);
    geo.push({ id: p.id, y0, y1, Y });
    out.push(`<text class="atm-t" x="2" y="${y0 - 10}">${esc(p.title)}</text>`);
    for (const tk of niceTicks(lo, hi, 2)) out.push(`<line class="atm-grid" x1="${ml}" x2="${W - mr}" y1="${Y(tk).toFixed(1)}" y2="${Y(tk).toFixed(1)}"/><text class="atm-ax" x="${ml - 6}" y="${(Y(tk) + 3.5).toFixed(1)}" text-anchor="end">${esc(p.fmt(tk))}</text>`);
    if (p.band) {
      const up = pts.filter((s) => num(s[p.band[1]])), dn = pts.filter((s) => num(s[p.band[0]])).reverse();
      if (up.length > 1) out.push(`<path class="atm-band" d="M${up.map((s) => `${X(s.ts).toFixed(1)},${Y(s[p.band[1]]).toFixed(1)}`).join("L")}L${dn.map((s) => `${X(s.ts).toFixed(1)},${Y(s[p.band[0]]).toFixed(1)}`).join("L")}Z"/>`);
    }
    for (const r of p.ref || []) {
      const ry = Y(r.v).toFixed(1);
      out.push(`<line class="atm-ref" x1="${ml}" x2="${W - mr}" y1="${ry}" y2="${ry}"/><text class="atm-reflab" x="${W - mr - 4}" y="${(+ry - 4).toFixed(1)}" text-anchor="end">${esc(r.label)}</text>`);
    }
    out.push(`<path class="atm-line" d="${path(pts, X, Y, p.key)}"/>`);
    const lastP = [...pts].reverse().find((s) => num(s[p.key]));
    if (lastP) out.push(`<circle class="atm-dot" cx="${X(lastP.ts).toFixed(1)}" cy="${Y(lastP[p.key]).toFixed(1)}" r="3.2"/><text class="atm-end" x="${(X(lastP.ts) + 8).toFixed(1)}" y="${(Y(lastP[p.key]) + 4).toFixed(1)}">${esc(p.fmt(lastP[p.key]))}</text>`);
  });
  // eje de tiempo compartido
  const ay = top + panels.length * (ph + gap) - 6;
  const nt = 6;
  for (let i = 0; i < nt; i++) { const t = t0 + (tspan * i) / (nt - 1); out.push(`<text class="atm-ax" x="${X(t).toFixed(1)}" y="${ay + 14}" text-anchor="${i === 0 ? "start" : i === nt - 1 ? "end" : "middle"}">${esc(fmtDay(t))}</text>`); }
  // marcas: versiones de parámetros (color por autor) y de la app (más claras)
  const yTop = geo[0].y0 - 2, yBot = geo[geo.length - 1].y1;
  const marks = ((h.markers) || []).filter((m) => num(m.ts) && m.ts >= t0 && m.ts <= t1 + 1);
  const model = { marks: [] };
  let lastLabelX = -99;
  marks.forEach((m, i) => {
    const x = X(m.ts), isApp = m.kind === "app_version";
    const kind = isApp ? "app" : authorKind(m.author);
    const lab = isApp ? `app ${m.version}` : `v${m.n}${kind === "user" ? ` ${L("tú", "you")}` : kind === "undo" ? ` ${authorKind(m.author) === "undo" && m.author === "reset" ? "reset" : L("deshacer", "undo")}` : ""}`;
    const showLab = x - lastLabelX > 54; if (showLab) lastLabelX = x;
    geo.forEach((g) => out.push(`<line class="atm-mk atm-mk-${kind}" x1="${x.toFixed(1)}" x2="${x.toFixed(1)}" y1="${g.y0 - 2}" y2="${g.y1}"/>`));
    if (showLab) out.push(`<text class="atm-mklab atm-mkt-${kind}" x="${(x + 3).toFixed(1)}" y="${yTop + 6}">${esc(lab)}</text>`);
    if (!isApp) out.push(`<rect class="atm-hit" data-mark="${i}" data-n="${m.n}" x="${(x - 5).toFixed(1)}" y="${yTop}" width="10" height="${(yBot - yTop).toFixed(1)}" tabindex="0" role="button" aria-label="${esc(lab)}"/>`);
    model.marks.push({ i, x, kind, label: lab, n: m.n, author: m.author, diff: m.diff, ts: m.ts, version: m.version });
  });
  out.push("</svg>");
  return { svg: out.join(""), model };
}
