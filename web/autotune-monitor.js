// Monitor → Autotune (0.38.4): Salud, Cronología, Versiones y Tokens gastados. Estilo plano, páginas en vez de scroll.
// El Monitor se repinta cada 1,5 s; esta vista guarda su propio nodo y su estado para no parpadear ni perder el cursor.
import { L, EN } from "./i18n.js";
import { chartsSVG, tilesHTML, authorKind, authorName, spark } from "./autotune-charts.js";
import { title, trText, fmtVal, riskChip, stateChip, ago, whenText, cardAction } from "./autotune.js";

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const root = document.createElement("div");
root.id = "atm-root"; root.className = "atm";
const S = { api: null, view: "health", days: 30, tokensMode: "tokens", health: null, hist: null, histPage: 1, ver: null, verPage: 1, sel: null, vs: null, impact: null, compare: false,
  editLabel: false, status: null, msg: "", loaded: {}, tipCache: {}, marks: [] };
const VIEWS = () => [["health", L("Salud", "Health")], ["timeline", L("Cronología", "Timeline")], ["versions", L("Versiones", "Versions")], ["tokens", L("Tokens gastados", "Tokens spent")]];

export function mountAutotune(host, api) {
  S.api = api;
  host.replaceWith(root);
  if (!S.started) { S.started = true; root.addEventListener("click", onClick); root.addEventListener("change", onChange); root.addEventListener("mouseover", onHover); root.addEventListener("mouseout", () => hideTip()); root.addEventListener("focusin", onHover); }
  if (!S.loaded[S.view] || Date.now() - S.loaded[S.view] > 30000) refresh(); else if (!root.firstChild) paint();
}
// el Monitor llama aquí al abrirse de nuevo
export function resetAutotune() { S.loaded = {}; S.tipCache = {}; }

async function refresh() {
  S.loaded[S.view] = Date.now();
  const g = (p) => S.api(p).catch(() => null);
  if (S.view === "health") S.health = await g(`/api/autotune/health?days=${S.days}`);
  else if (S.view === "timeline") S.hist = await g(`/api/autotune/history?page=${S.histPage}&per=5`);
  else if (S.view === "versions") await loadVersions();
  else if (S.view === "tokens") { S.status = await g("/api/autotune"); S.hist = await g("/api/autotune/history?page=1&per=1"); }
  paint();
}
async function loadVersions() {
  const g = (p) => S.api(p).catch(() => null);
  S.ver = await g(`/api/autotune/versions?page=${S.verPage}&per=6`);
  const list = (S.ver && S.ver.versions) || [];
  if (!S.sel || (!list.find((v) => v.n === S.sel) && !S.selPinned)) S.sel = list.length ? (S.verPage === 1 ? list[0].n : list[0].n) : null;
  S.impact = S.sel ? await g(`/api/autotune/versions/${S.sel}/impact${S.vs ? `?vs=${S.vs}` : ""}`) : null;
}

function paint() {
  const body = S.view === "health" ? healthView() : S.view === "timeline" ? timelineView() : S.view === "versions" ? versionsView() : tokensView();
  const rng = S.view === "health" ? `<div class="at-seg atm-range" role="group">${[7, 30, 90].map((d) => `<button type="button" data-atm-days="${d}" class="${S.days === d ? "on" : ""}">${d}${L("d", "d")}</button>`).join("")}</div>` : "";
  root.innerHTML = `<div class="atm-top"><nav class="subtabs atm-views">${VIEWS().map(([k, t]) => `<button type="button" data-atm-view="${k}" class="${S.view === k ? "on" : ""}">${t}</button>`).join("")}</nav>${rng}</div><div class="atm-body atm-v-${S.view}">${body}</div>`;
}

// ------------------------------------------------------------------ Salud
function ladderHTML(rows) {
  rows = rows || [];
  const per = 6, pages = Math.max(1, Math.ceil(rows.length / per)), p = Math.min(S.ladderPage || 1, pages); S.ladderPage = p;
  const step = ["", L("solo remoto", "remote only"), L("local primero", "local first"), L("solo local", "local only"), L("receta o regla", "recipe or rule")];
  return `<div class="atm-ladder"><h4>${L("Escalera por rol", "Ladder per role")}</h4>${rows.length ? rows.slice((p - 1) * per, p * per).map((r) => `<div class="atm-lrow" title="${esc(step[r.step] || "")}"><span class="atm-lname">${esc(String(r.role).replace(/_/g, " "))}</span>
      <span class="atm-steps" aria-label="${esc(step[r.step] || "")}">${[1, 2, 3, 4].map((i) => `<i class="${i <= r.step ? "on" : ""}"></i>`).join("")}</span>${r.last_change_ts ? `<small>${esc(whenText(r.last_change_ts))}</small>` : ""}</div>`).join("")
    : `<p class="hint">${L("Aún no hay roles con historial.", "No roles with history yet.")}</p>`}
    ${pages > 1 ? `<div class="atm-lpg"><button type="button" data-atm-lpage="-1" ${p <= 1 ? "disabled" : ""}>‹</button><span>${p} / ${pages}</span><button type="button" data-atm-lpage="1" ${p >= pages ? "disabled" : ""}>›</button></div>` : ""}</div>`;
}
function healthView() {
  const h = S.health;
  if (!h) return `<div class="at-empty"><h4>${L("Autotune no está disponible", "Autotune is not available")}</h4><p class="hint">${L("No puedo leer los datos de salud.", "Can't read the health data.")}</p></div>`;
  const c = chartsSVG(h, { mode: S.tokensMode, W: 800, panelH: 84 });
  S.marks = (c.model && c.model.marks) || [];
  const empty = c.model && c.model.empty;
  const prov = h.provisional ? `<span class="at-chip at-chip-new atm-prov" title="${L("Hacen falta más días de datos para fiarse de estas curvas", "More days of data are needed before trusting these curves")}">${L(`Provisional: ${h.days_of_data} d de datos`, `Provisional: ${h.days_of_data} d of data`)}</span>` : "";
  const legend = `<div class="atm-legend"><span><i class="atm-sw atm-mk-auto"></i>autotune</span><span><i class="atm-sw atm-mk-user"></i>${L("tú", "you")}</span><span><i class="atm-sw atm-mk-undo"></i>${L("deshacer (discontinua)", "undo (dashed)")}</span><span><i class="atm-sw atm-mk-app"></i>${L("versión de la app", "app version")}</span></div>`;
  if (empty) return `${tilesHTML(h)}<div class="at-empty atm-empty"><h4>${L("Todavía no hay datos", "No data yet")}</h4><p class="hint">${L("Cuando hables con Maestro unos días, aquí verás el goodput, la aceptación, los tokens y cuánto depende de la IA remota, con cada cambio de parámetros marcado.", "After a few days of talking to Maestro you will see goodput, acceptance, tokens and remote dependency here, with every parameter change marked.")}</p>${prov}</div>`;
  return `${tilesHTML(h)}<div class="atm-main"><div class="atm-chartwrap">${c.svg}<div class="atm-tip" hidden></div></div>
    <aside class="atm-side">${prov ? `<div>${prov}</div>` : ""}
      <label class="atm-tgl"><span>${L("Tercer gráfico", "Third chart")}</span><span class="at-seg"><button type="button" data-atm-tok="tokens" class="${S.tokensMode === "tokens" ? "on" : ""}">${L("Tokens", "Tokens")}</button><button type="button" data-atm-tok="p95" class="${S.tokensMode === "p95" ? "on" : ""}">p95</button></span></label>
      ${ladderHTML(h.ladder)}${legend}
      <p class="hint atm-slo">SLO: ${L("primer token", "first token")} ≤ ${esc(((h.slo || {}).start_ms || 0) / 1000)} s · ${L("respuesta", "answer")} ≤ ${esc(((h.slo || {}).finish_ms || 0) / 1000)} s · ${h.requests} ${L("peticiones", "requests")}</p></aside></div>`;
}

// ------------------------------------------------------------------ Cronología
function timelineView() {
  const h = S.hist;
  if (!h) return `<div class="at-empty"><h4>${L("Autotune no está disponible", "Autotune is not available")}</h4></div>`;
  const pages = Math.max(1, Math.ceil((h.total || 0) / 5));
  if (!(h.changes || []).length) return `<div class="at-empty atm-empty"><h4>${L("Sin cambios todavía", "No changes yet")}</h4><p class="hint">${L("Cada propuesta, cambio aplicado y veredicto de Autotune se apunta aquí, con su estado y la observación en curso.", "Every Autotune proposal, applied change and verdict is listed here, with its status and the observation in progress.")}</p></div>`;
  return `<div class="atm-tl">${h.changes.map((c) => {
    const o = c.observe && c.observe.total ? Math.min(100, Math.round((c.observe.done / c.observe.total) * 100)) : null;
    const undo = ["applied", "observing", "kept"].includes(c.state);
    return `<div class="atm-tlrow" data-at-card="${esc(c.id)}"><div class="atm-tl-main"><b>${esc(title(c))}</b><code>${c.key ? `${esc(c.key)} ${esc(fmtVal(c.from, c.key))} → ${esc(fmtVal(c.to, c.key))}` : ""}</code>
      ${c.state === "rejected_by_gate" || c.state === "muted" ? `<small class="hint">${esc(trText(c.reason) || "")}</small>` : `<small class="hint">${esc(trText(c.expected) || "")}</small>`}
      ${o !== null ? `<div class="at-obs"><div class="at-bar"><i style="width:${o}%"></i></div><small>${L(`${c.observe.done} de ${c.observe.total} respuestas`, `${c.observe.done} of ${c.observe.total} replies`)}</small></div>` : ""}</div>
      <div class="atm-tl-spark">${Array.isArray(c.sparkline) && c.sparkline.length > 1 ? `${spark(c.sparkline, { w: 110, h: 28 })}<small>${L("goodput antes y después", "goodput before and after")}</small>` : ""}</div>
      <div class="atm-tl-r">${riskChip(c.risk)}${stateChip(c.state)}<small class="hint">${esc(ago(c.ts))}</small>${undo ? `<button type="button" data-at-act="undo" data-id="${esc(c.id)}">${L("Deshacer", "Undo")}</button>` : ""}</div></div>`;
  }).join("")}</div>${pager("hist", S.histPage, pages)}`;
}
const pager = (n, p, pages) => `<div class="at-pager"><button type="button" data-atm-pg="${n}:-1" ${p <= 1 ? "disabled" : ""}>${L("Anterior", "Previous")}</button><span>${L("Página", "Page")} ${p} ${L("de", "of")} ${pages}</span><button type="button" data-atm-pg="${n}:1" ${p >= pages ? "disabled" : ""}>${L("Siguiente", "Next")}</button></div>`;

// ------------------------------------------------------------------ Versiones
const diffChips = (diff) => Object.entries(diff || {}).slice(0, 3).map(([k, v]) => `<span class="atm-dchip">${esc(String(k).split(".").slice(-1)[0])} ${esc(fmtVal(v[0], k))}→${esc(fmtVal(v[1], k))}</span>`).join("") + (Object.keys(diff || {}).length > 3 ? `<span class="atm-dchip">+${Object.keys(diff).length - 3}</span>` : "");
const authorChip = (a) => `<span class="atm-auth atm-auth-${authorKind(a)}">${esc(authorName(a))}</span>`;
const METRICS = () => ({
  goodput: [L("Goodput", "Goodput"), "pct"], acceptance: [L("Tasa de aceptación", "Acceptance rate"), "rate"], schema_ok: [L("Formato correcto", "Schema OK"), "pct"],
  tokens_per_request: [L("Tokens por petición", "Tokens per request"), "int"], ttft_p50: [L("Primer token p50", "First token p50"), "ms"], total_p50: [L("Tiempo total p50", "Total time p50"), "ms"],
  local_share: [L("Reparto local", "Local share"), "pct"], remote_share: [L("Reparto remoto", "Remote share"), "pct"],
});
const fv = (v, t) => (v == null ? "—" : t === "pct" ? `${Math.round(v * 100)}%` : t === "rate" ? v.toFixed(2) : t === "ms" ? (v >= 1000 ? `${(v / 1000).toFixed(1)} s` : `${Math.round(v)} ms`) : String(Math.round(v)));
function chg(m, t) {
  if (m.delta == null) return "—";
  const d = m.delta, s = d > 0 ? "+" : d < 0 ? "−" : "", a = Math.abs(d);
  return t === "pct" ? `${s}${(a * 100).toFixed(a < 0.1 ? 1 : 0)} pts` : t === "rate" ? `${s}${a.toFixed(2)}` : t === "ms" ? `${s}${a >= 1000 ? (a / 1000).toFixed(1) + " s" : Math.round(a) + " ms"}` : m.a ? `${s}${Math.round((a / m.a) * 100)}%` : `${s}${Math.round(a)}`;
}
function band(m, t) {
  const b = m.band_b; if (!b || b[0] == null) return "";
  const half = (b[1] - b[0]) / 2;
  return `±${t === "pct" ? (half * 100).toFixed(half < 0.1 ? 1 : 0) : t === "rate" ? half.toFixed(2) : t === "ms" ? (half >= 1000 ? (half / 1000).toFixed(1) + " s" : Math.round(half) + " ms") : Math.round(half)}`;
}
const VERD = () => ({ better: L("mejor", "better"), worse: L("peor", "worse"), flat: L("igual", "same"), inconclusive: L("no concluyente", "Inconclusive") });
function versionsView() {
  const v = S.ver;
  if (!v) return `<div class="at-empty"><h4>${L("Autotune no está disponible", "Autotune is not available")}</h4></div>`;
  const list = v.versions || [];
  if (!list.length) return `<div class="at-empty atm-empty"><h4>${L("Todavía no hay versiones", "No versions yet")}</h4><p class="hint">${L("Cada cambio de un parámetro ajustable, lo haga quien lo haga, crea una versión numerada. Así se mide qué efecto tuvo.", "Every change to a tunable parameter, whoever makes it, creates a numbered version. That is how its effect is measured.")}</p></div>`;
  const pages = Math.max(1, Math.ceil(v.total / 6));
  const im = S.impact, cur = v.current;
  const left = `<div class="atm-vlist">${list.map((x) => `<button type="button" class="atm-vrow${x.n === S.sel ? " on" : ""}" data-atm-ver="${x.n}"><span class="atm-vh"><b>v${x.n}</b>${x.n === cur ? `<em class="at-chip at-chip-ok">${L("actual", "current")}</em>` : ""}${x.label ? `<em class="at-chip at-chip-off">${esc(x.label)}</em>` : ""}${authorChip(x.author)}</span><span class="atm-vd">${diffChips(x.diff) || `<small class="hint">${esc(x.message || "")}</small>`}</span></button>`).join("")}</div>${pager("ver", S.verPage, pages)}`;
  const rows = im ? Object.keys(METRICS()).filter((k) => im.metrics && im.metrics[k]).map((k) => {
    const [name, t] = METRICS()[k], m = im.metrics[k];
    return `<tr><td>${esc(name)}</td><td>${fv(m.a, t)}</td><td>${fv(m.b, t)}</td><td class="atm-chg atm-${m.verdict}">${esc(chg(m, t))}</td><td>${esc(band(m, t))}</td><td><span class="atm-verd atm-verd-${m.verdict}">${esc(VERD()[m.verdict] || m.verdict)}</span></td></tr>`;
  }).join("") : "";
  const sv = list.find((x) => x.n === S.sel) || { n: S.sel };
  const conf = im && (im.confounders || []).length ? im.confounders.map((c) => ({ app_version: L("la versión de la app cambió", "app version changed"), provider: L("cambió el proveedor", "provider changed"), request_mix: L("cambió el tipo de peticiones", "request mix changed") }[c.kind] || c.kind)).join(" · ") : L("Misma versión de la app, mismo proveedor, peticiones parecidas.", "Same app version, same provider, similar request mix.");
  const nA = im ? Math.max(0, ...Object.values(im.metrics || {}).map((m) => m.n_a || 0)) : 0, nB = im ? Math.max(0, ...Object.values(im.metrics || {}).map((m) => m.n_b || 0)) : 0;
  const all = Array.from({ length: cur }, (_, i) => cur - i);
  const right = `<div class="atm-vdetail"><h4>v${S.sel} ${L("frente a", "vs")} ${im ? `v${im.vs}` : "—"} ${im && S.vs ? "" : L("(su padre)", "(its parent)")}</h4>
    <div class="atm-vdiff">${im && im.diff && Object.keys(im.diff).length ? Object.entries(im.diff).map(([k, d]) => `<code>${esc(k)}: ${esc(fmtVal(d[0], k))} → ${esc(fmtVal(d[1], k))}</code>`).join("") : `<code>${L("sin cambios de valores", "no value changes")}</code>`}</div>
    ${im && rows ? `<table class="atm-imp"><thead><tr><th>${L("Métrica", "Metric")}</th><th>v${im.vs}</th><th>v${im.version}</th><th>${L("Cambio", "Change")}</th><th>${L("Banda", "Band")}</th><th></th></tr></thead><tbody>${rows}</tbody></table>
      <p class="hint">n = ${nA} ${L("peticiones", "requests")} (v${im.vs}) vs ${nB} (v${im.version}) · ${L("Muestra mínima", "Minimum sample")}: ${im.min_requests} ${L("por lado", "per side")}</p><p class="hint">${esc(conf)}</p>`
      : `<p class="hint">${L("Esta versión no tiene padre con el que compararla, o aún no hay datos.", "This version has no parent to compare with, or there is no data yet.")}</p>`}
    <div class="atm-vfoot"><span class="atm-vlabel">${S.editLabel ? `<input type="text" maxlength="80" data-atm-labelin value="${esc(sv.label || "")}" placeholder="${L("p. ej. bueno para latin", "e.g. good for latin")}"><button type="button" class="primary" data-atm-labelsave>${L("Guardar", "Save")}</button>` : sv.label ? `${L("Etiqueta", "Label")}: ${esc(sv.label)}` : ""}</span>
      <span class="atm-vbtns">${S.compare ? `<select data-atm-vs aria-label="${L("Comparar con", "Compare with")}"><option value="">${L("Su padre", "Its parent")}</option>${all.filter((n) => n !== S.sel).map((n) => `<option value="${n}"${S.vs === n ? " selected" : ""}>v${n}</option>`).join("")}</select>` : ""}
      <button type="button" data-atm-compare class="${S.compare ? "on" : ""}">${L("Comparar…", "Compare…")}</button><button type="button" data-atm-label>${L("Etiqueta", "Label")}</button>
      <button type="button" class="primary" data-atm-restore ${S.sel === cur ? "disabled" : ""}>${S.restoreSure ? L("¿Seguro? Pulsa otra vez", "Sure? Press again") : L("Restaurar esta versión", "Restore this version")}</button></span></div>
    ${S.msg ? `<p class="hint at-msg">${esc(S.msg)}</p>` : ""}</div>`;
  return `<div class="atm-vgrid"><div class="atm-vleft">${left}</div>${right}</div>`;
}

// ------------------------------------------------------------------ Tokens gastados
function tokensView() {
  const d = S.status;
  if (!d) return `<div class="at-empty"><h4>${L("Autotune no está disponible", "Autotune is not available")}</h4></div>`;
  const t = d.tokens_spent || { in: 0, out: 0, runs: 0 };
  const runs = (S.hist && S.hist.runs) || [];
  const fmt = (n) => (n >= 1000 ? `${(n / 1000).toFixed(1)}k` : String(n));
  return `<div class="atm-tiles atm-tiles3"><div class="atm-tile"><small>${L("Tokens de entrada", "Input tokens")}</small><b>${fmt(t.in)}</b><em>${L("revisor LLM", "LLM reviewer")}</em></div><div class="atm-tile"><small>${L("Tokens de salida", "Output tokens")}</small><b>${fmt(t.out)}</b><em>${L("revisor LLM", "LLM reviewer")}</em></div><div class="atm-tile"><small>${L("Ejecuciones", "Runs")}</small><b>${t.runs}</b><em>${L("recientes", "recent")}</em></div></div>
   ${runs.length ? `<table class="atm-imp atm-runs"><thead><tr><th>${L("Cuándo", "When")}</th><th>${L("Disparo", "Trigger")}</th><th>${L("Estado", "Status")}</th><th>${L("Candidatos", "Candidates")}</th><th>${L("Revisor", "Reviewer")}</th><th>${L("Tokens (ent.→sal.)", "Tokens (in→out)")}</th></tr></thead><tbody>
     ${runs.slice(0, 7).map((r) => `<tr><td>${esc(whenText(r.ts))}</td><td>${esc(r.trigger || "")}</td><td>${r.status === "skipped" ? `<span class="at-chip at-chip-off">${L("omitida", "skipped")}</span>` : `<span class="at-chip at-chip-ok">ok</span>`}</td><td>${r.candidates}</td><td>${esc(r.reviewer || "—")}</td><td>${r.tokens_in}→${r.tokens_out}</td></tr>`).join("")}</tbody></table>
     <p class="hint">${L("Las reglas cuestan 0 tokens; sin datos nuevos no se ejecuta nada. Lo que gasta el revisor queda en el registro con «autotune».", "Rules cost 0 tokens; with no new data nothing runs. What the reviewer spends is in the ledger as «autotune».")}</p>`
     : `<div class="at-empty atm-empty"><h4>${L("Aún no ha gastado nada", "Nothing spent yet")}</h4><p class="hint">${L("Las reglas cuestan 0 tokens. Solo el revisor LLM opcional gasta algunos (unos 2 000 de entrada y 400 de salida por revisión), y aquí quedará apuntado.", "Rules cost 0 tokens. Only the optional LLM reviewer spends some (about 2,000 in and 400 out per review), and it will be listed here.")}</p></div>`}`;
}

// ------------------------------------------------------------------ eventos
async function onClick(e) {
  const t = e.target.closest("button, rect[data-mark]"); if (!t) return;
  const ds = t.dataset;
  if (ds.atmView) { S.view = ds.atmView; S.msg = ""; return refresh(); }
  if (ds.atmDays) { S.days = +ds.atmDays; return refresh(); }
  if (ds.atmTok) { S.tokensMode = ds.atmTok; return paint(); }
  if (ds.atmLpage) { S.ladderPage = (S.ladderPage || 1) + +ds.atmLpage; return paint(); }
  if (ds.mark !== undefined) { const m = S.marks[+ds.mark]; if (m && m.n) { S.sel = m.n; S.selPinned = true; S.vs = null; S.compare = false; S.view = "versions"; S.verPage = 1; await S.api(`/api/autotune/versions?page=1&per=100`).then((r) => { const i = (r.versions || []).findIndex((x) => x.n === m.n); S.verPage = i < 0 ? 1 : Math.floor(i / 6) + 1; }).catch(() => {}); return refresh(); } return; }
  if (ds.atmPg) { const [n, k] = ds.atmPg.split(":"); if (n === "hist") S.histPage += +k; else S.verPage += +k; return refresh(); }
  if (ds.atmVer) { S.sel = +ds.atmVer; S.selPinned = true; S.vs = null; S.compare = false; S.restoreSure = false; S.editLabel = false; S.msg = ""; return refresh(); }
  if (ds.atmCompare !== undefined) { S.compare = !S.compare; if (!S.compare) { S.vs = null; return refresh(); } return paint(); }
  if (ds.atmLabel !== undefined) { S.editLabel = !S.editLabel; return paint(); }
  if (ds.atmLabelsave !== undefined) { const i = root.querySelector("[data-atm-labelin]"); await S.api("/api/autotune/versions/label", { n: S.sel, label: i ? i.value : "" }).catch(() => {}); S.editLabel = false; return refresh(); }
  if (ds.atmRestore !== undefined) {
    if (!S.restoreSure) { S.restoreSure = true; return paint(); }
    S.restoreSure = false;
    try { const r = await S.api("/api/autotune/versions/restore", { n: S.sel }); S.msg = L(`Restaurada: ahora está en vigor la versión v${r.current || r.param_version || ""}.`, `Restored: version v${r.current || r.param_version || ""} is now in force.`); S.selPinned = false; S.sel = null; S.verPage = 1; }
    catch (err) { S.msg = err.message; }
    S.loaded = {}; return refresh();
  }
  if (ds.atAct) return cardAction(S.api, t, () => { S.loaded = {}; refresh(); });
}
function onChange(e) {
  const s = e.target.closest("[data-atm-vs]"); if (!s) return;
  S.vs = s.value ? +s.value : null; refresh();
}

// Burbuja al pasar el ratón por una marca de versión: el diff y, cuando llega, el veredicto del impacto
function hideTip() { const t = root.querySelector(".atm-tip"); if (t) t.hidden = true; }
async function onHover(e) {
  const r = e.target.closest && e.target.closest("rect[data-mark]"); if (!r) return;
  const m = S.marks[+r.dataset.mark], tip = root.querySelector(".atm-tip"), wrap = root.querySelector(".atm-chartwrap"); if (!m || !tip) return;
  const place = () => { const wb = wrap.getBoundingClientRect(), rb = r.getBoundingClientRect(); const left = rb.left - wb.left + 12; tip.style.left = `${Math.min(left, wb.width - tip.offsetWidth - 4)}px`; tip.style.top = `${Math.max(8, rb.top - wb.top + 28)}px`; };
  const verdictLine = (im) => {
    if (!im) return `<small class="hint">${L("Calculando impacto…", "Computing impact…")}</small>`;
    const ms = im.metrics || {}, pick = ["tokens_per_request", "goodput", "acceptance"].filter((k) => ms[k] && ms[k].verdict !== "inconclusive" && ms[k].verdict !== "flat");
    if (!pick.length) return `<small>${L("Impacto: no concluyente todavía", "Impact: inconclusive so far")}</small>`;
    const k = pick[0], mm = ms[k], [nm, ty] = METRICS()[k];
    return `<small>${esc(nm)} ${esc(chg(mm, ty))} · ${esc(VERD()[mm.verdict])}</small>`;
  };
  const draw = (im) => { tip.innerHTML = `<b>${esc(m.label)} · ${esc(authorName(m.author))}</b>${Object.entries(m.diff || {}).slice(0, 3).map(([k, d]) => `<div class="atm-tipd">${esc(String(k).split(".").slice(-1)[0])} ${esc(fmtVal(d[0], k))} → ${esc(fmtVal(d[1], k))}</div>`).join("")}${verdictLine(im)}`; tip.hidden = false; place(); };
  draw(S.tipCache[m.n]);
  if (!S.tipCache[m.n]) { const im = await S.api(`/api/autotune/versions/${m.n}/impact`).catch(() => null); if (im) { S.tipCache[m.n] = im; if (!tip.hidden && tip.querySelector("b").textContent.startsWith(m.label)) draw(im); } }
}
