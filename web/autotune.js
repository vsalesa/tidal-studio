// Autotune (0.38.4): Ajustes → Autotune, la tarjeta del chat y el aviso (badge). Todo lo decide el servidor (server/autotune.py);
// aquí solo se pinta y se envían los botones. Estilo plano: rellenos, sin bordes, sin scroll (páginas).
import { L, EN } from "./i18n.js";
import { spark } from "./autotune-charts.js";

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const $ = (s, r = document) => r.querySelector(s);

// ------------------------------------------------------------------ ayudas comunes (también las usa el Monitor)
export const title = (c) => (EN ? c.title_en || c.title_es : c.title_es || c.title_en) || c.key || "";
export const AUTO_CAP = 1800;   // tope «automático» de router.max_tokens (server/autotune_metrics.AUTO_CAP)
export function fmtVal(v, key) {
  // 0 en max_tokens significa «automático»: mostramos el valor efectivo para que bajar de 0 a 1350 se lea como bajada.
  if (v === 0 && typeof key === "string" && /(^|\.)max_tokens$/.test(key)) return key === "router.max_tokens" ? `auto (${AUTO_CAP})` : "auto";
  if (v === null || v === undefined || v === "") return "—";
  if (Array.isArray(v)) return v.join(", ");
  if (typeof v === "object") return v.template ? `“${v.template}”` : JSON.stringify(v);
  if (typeof v === "boolean") return v ? L("sí", "yes") : L("no", "no");
  return String(v);
}
export const RISK = () => ({ low: L("Bajo", "Low"), medium: L("Medio", "Medium"), high: L("Alto", "High") });
export const riskChip = (r) => `<span class="at-risk at-risk-${esc(r || "low")}">${esc(RISK()[r] || r || "")}</span>`;
export function ago(ts) {
  if (!ts) return "—";
  const s = Math.max(0, Date.now() / 1000 - ts);
  if (s < 90) return L("ahora", "just now");
  if (s < 3600) return L(`hace ${Math.round(s / 60)} min`, `${Math.round(s / 60)} min ago`);
  if (s < 86400) return L(`hace ${Math.round(s / 3600)} h`, `${Math.round(s / 3600)} h ago`);
  return L(`hace ${Math.round(s / 86400)} d`, `${Math.round(s / 86400)} d ago`);
}
export function whenText(ts) {
  if (!ts) return "—";
  const d = new Date(ts * 1000);
  return d.toLocaleString(EN ? "en-GB" : "es-ES", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}
const STATE = () => ({
  proposed: [L("Propuesto", "Proposed"), "new"], queued_in_inbox: [L("En la bandeja", "In inbox"), "new"], rejected_by_gate: [L("Rechazado por el filtro", "Rejected by gate"), "off"],
  muted: [L("Silenciado", "Muted"), "off"], dismissed: [L("Descartado", "Dismissed"), "off"], approved: [L("Aprobado", "Approved"), "obs"], applied: [L("Aplicado", "Applied"), "obs"],
  observing: [L("Observando", "Observing"), "obs"], kept: [L("Mantenido", "Kept"), "ok"], reverted: [L("Revertido", "Reverted"), "bad"],
});
export const stateChip = (s) => { const [t, k] = STATE()[s] || [s, "off"]; return `<span class="at-chip at-chip-${k}">${esc(t)}</span>`; };
export const KINDS = () => ({ change: L("Ajuste", "Change"), recipe: L("Receta aprendida", "Learned recipe"), digest: L("Resumen", "Digest"), verdict: L("Veredicto", "Verdict") });

// ------------------------------------------------------------------ tarjeta (chat y bandeja)
const canAct = (c) => c.state === "proposed" || c.state === "queued_in_inbox";
const canUndo = (c) => ["applied", "observing", "kept"].includes(c.state);
function changeLine(c) {
  if (c.kind === "recipe") return `<div class="at-diff"><span class="at-key">${L("receta", "recipe")}</span> <span class="at-to">${esc(fmtVal(c.to))}</span></div>`;
  if (!c.key) return "";
  return `<div class="at-diff"><span class="at-key">${esc(String(c.key).replace(/^agents\.roles\./, "").replace(/^router\./, ""))}</span> <span class="at-from">${esc(fmtVal(c.from, c.key))}</span> <span class="at-arrow">→</span> <span class="at-to">${esc(fmtVal(c.to, c.key))}</span></div>`;
}
// Textos de las reglas (los genera el servidor en inglés): traducción al español de los conocidos; lo demás queda tal cual.
const ES_EXPECTED = { "Fewer answers cut off while still being written.": "Menos respuestas cortadas mientras se escriben.", "Fewer cut-off answers.": "Menos respuestas cortadas.",
  "Fewer tokens reserved per answer; same answers.": "Menos tokens reservados por respuesta; mismas respuestas.", "Fewer undone or rejected answers for this role.": "Menos respuestas deshechas o rechazadas en este rol.",
  "Fewer wrong local answers.": "Menos respuestas locales equivocadas.", "Free answers from the local model for this role; Maestro stays as fallback.": "Respuestas gratis del modelo local en este rol; Maestro queda de respaldo.",
  "No remote fallback for this role.": "Sin respaldo remoto en este rol.", "Smaller prompts, faster first token.": "Prompts más pequeños, primer token más rápido.",
  "More answers stay local.": "Más respuestas se quedan en local.", "Fewer remote calls for volume requests.": "Menos llamadas remotas para el volumen." };
const ES_PATTERNS = [[/^About (\d+)% fewer tokens reserved per answer \(one step\), same quality\.$/, "Unos $1% menos de tokens reservados por respuesta (un paso), misma calidad."],
  [/^p95 of output is (\d+) tokens, under (\d+)% of the (\d+) cap, with no truncations\.$/, "El p95 de salida es de $1 tokens, menos del $2% del tope de $3, sin truncamientos."],
  [/^(\d+) answers filled at least 95% of the (\d+) token cap\.$/, "$1 respuestas llenaron al menos el 95% del tope de $2 tokens."],
  [/^Local first has accepted (.+) over (\d+) signals\.$/, "Local primero se ha aceptado un $1 en $2 señales."]];
export function trText(t) {
  if (EN || !t) return t;
  if (ES_EXPECTED[t]) return ES_EXPECTED[t];
  for (const [re, to] of ES_PATTERNS) if (re.test(t)) return t.replace(re, to);
  return t;
}
const ES_METRIC = { gen_out_p95: "salida p95", cap_effective: "tope efectivo", truncations: "truncamientos", goodput_pct: "goodput %", ttft_p50: "primer token p50", tokens_in_p50: "tokens de entrada p50",
  role_accept: "aceptación del rol", role_bad_json: "JSON incorrecto del rol", local_bad: "locales malas", cancelled_progressing: "canceladas en curso", role_last_n_fails: "fallos recientes", role_last_n_wins: "aciertos recientes", local_declines: "locales rechazadas" };
const metricName = (m) => (EN ? "" : ES_METRIC[m]) || String(m || "").replace(/_/g, " ");
function evidenceLine(c) {
  return (c.evidence || []).filter((e) => e.metric !== "cap_effective").slice(0, 3).map((e) => `<span>${esc(metricName(e.metric))} <b>${esc(fmtVal(e.value))}</b>${e.n ? ` · n=${esc(e.n)}` : ""}${e.window_days ? ` · ${esc(e.window_days)} ${L("d", "d")}` : ""}</span>`).join("");
}
function observeBar(c) {
  const o = c.observe; if (!o || !o.total) return "";
  const pct = Math.min(100, Math.round((o.done / o.total) * 100));
  return `<div class="at-obs"><div class="at-bar"><i style="width:${pct}%"></i></div><small>${L(`Observando: ${o.done} de ${o.total} respuestas`, `Observing: ${o.done} of ${o.total} replies`)}</small></div>`;
}
function muteMenu(c) {
  return `<span class="at-mute"><button type="button" class="link" data-at-act="mute-open" data-id="${esc(c.id)}">${L("No volver a preguntar", "Don't ask again")}</button>
    <span class="at-mute-pick" hidden><button type="button" data-at-act="mute" data-id="${esc(c.id)}" data-days="7">${L("7 días", "7 days")}</button><button type="button" data-at-act="mute" data-id="${esc(c.id)}" data-days="30">${L("30 días", "30 days")}</button><button type="button" data-at-act="mute" data-id="${esc(c.id)}" data-days="0">${L("Siempre", "Forever")}</button></span></span>`;
}
function oneCard(c, { inner = false } = {}) {
  const kind = c.kind === "verdict" || c.verdict ? "verdict" : c.kind;
  const tone = c.state === "reverted" || c.verdict === "reverted" ? "bad" : ["applied", "observing", "kept"].includes(c.state) || c.verdict === "kept" ? "ok" : kind === "recipe" ? "recipe" : "new";
  const sp = Array.isArray(c.sparkline) && c.sparkline.length > 1 ? `<div class="at-spark">${spark(c.sparkline, { w: 120, h: 24 })}<small>${L("Goodput antes y después", "Goodput before and after")}</small></div>` : "";
  const acts = canAct(c)
    ? `<button type="button" class="primary" data-at-act="approve" data-id="${esc(c.id)}">${L("Aprobar", "Approve")}</button><button type="button" data-at-act="dismiss" data-id="${esc(c.id)}">${L("Descartar", "Dismiss")}</button><button type="button" data-at-act="why" data-id="${esc(c.id)}">${L("¿Por qué?", "Why?")}</button>`
    : canUndo(c) && kind !== "verdict" ? `<button type="button" data-at-act="undo" data-id="${esc(c.id)}">${L("Deshacer", "Undo")}</button><button type="button" data-at-act="why" data-id="${esc(c.id)}">${L("¿Por qué?", "Why?")}</button>`
    : c.explanation || c.reason ? `<button type="button" data-at-act="why" data-id="${esc(c.id)}">${L("¿Por qué?", "Why?")}</button>` : "";
  const note = c.state === "rejected_by_gate" || c.state === "muted" ? `<small class="at-reason">${esc(c.reason || "")}</small>` : "";
  return `<article class="at-card at-${tone}${inner ? " at-inner" : ""}" data-at-card="${esc(c.id)}">
    <div class="at-kind">${esc(KINDS()[kind] || kind)} ${stateChip(c.state)}</div>
    <h4>${esc(title(c))}</h4>${changeLine(c)}
    ${evidenceLine(c) ? `<div class="at-ev">${evidenceLine(c)}</div>` : ""}
    ${c.expected ? `<p class="at-exp">${esc(trText(c.expected))}</p>` : ""}${sp}${observeBar(c)}${note}
    <div class="at-why" hidden><p>${esc(trText(c.explanation || c.reason) || L("Sin explicación guardada.", "No stored explanation."))}</p></div>
    <div class="at-foot">${riskChip(c.risk)}${canAct(c) ? muteMenu(c) : ""}<span class="at-acts">${acts}</span></div></article>`;
}
export function cardHTML(c) {
  if (c.kind === "digest") {
    const items = c.items || [];
    return `<article class="at-card at-new at-digest" data-at-card="${esc(c.id)}"><div class="at-kind">${esc(KINDS().digest)}</div><h4>${esc(title(c))}</h4>
      <div class="at-items">${items.map((i) => oneCard(i, { inner: true })).join("")}</div></article>`;
  }
  return oneCard(c);
}

// Acciones de los botones de una tarjeta. onChange(cardNuevo|null) deja que quien la pintó la actualice.
export async function cardAction(api, btn, onChange) {
  const act = btn.dataset.atAct, id = btn.dataset.id, root = btn.closest("[data-at-card]");
  if (act === "why") { const w = $(".at-why", btn.closest(".at-card")); if (w) w.hidden = !w.hidden; return; }
  if (act === "mute-open") { const p = $(".at-mute-pick", btn.closest(".at-mute")); if (p) p.hidden = !p.hidden; return; }
  btn.disabled = true;
  try {
    const r = await api("/api/autotune/change", { id, action: act, ...(act === "mute" ? { days: +btn.dataset.days } : {}) });
    onChange && onChange(r.change || null, act, id);
  } catch (e) {
    btn.disabled = false;
    const f = $(".at-foot", root); if (f && !$(".at-err", f)) f.insertAdjacentHTML("afterbegin", `<small class="at-err">${esc(e.message)}</small>`);
  }
}

// ------------------------------------------------------------------ chat: consulta tras cada respuesta de Maestro
let lastPoll = 0;
export async function pollCards(api, { quiet = true } = {}) {
  if (Date.now() - lastPoll < 4000) return [];
  lastPoll = Date.now();
  try { const r = await api(`/api/autotune/cards?${quiet ? "quiet=1&" : ""}deliver=1`); return r.cards || []; } catch { return []; }
}
export const replyLabel = (a) => (a && (a.kind === "recipe" || a.kind === "cache") ? (EN ? a.label_en : a.label_es) || (a.kind === "recipe" ? L("receta aprendida", "learned recipe") : L("de la caché", "from cache")) : "");
export function replyLabelHTML(a) { const t = replyLabel(a); return t ? `<span class="at-reply-label">${esc(t)}</span>` : ""; }

// ------------------------------------------------------------------ Ajustes → Autotune
export async function refreshAutotuneBadge(api) {
  const b = $("#at-tab-badge"); if (!b) return;
  try { const d = await api("/api/autotune"); const n = d.badge || 0; b.textContent = n ? String(n) : ""; b.title = n ? `${L("Bandeja", "Inbox")} ${n}` : ""; b.hidden = !n; } catch { b.hidden = true; }
}

const REG_PAGE = 8, HIST_PAGE = 8;
let ST = null;   // estado de la vista: { api, el, view, d, ladder, reg, regPage, hist, histPage, health }

export async function renderAutotuneSettings(el, api) {
  ST = { api, el, view: ST ? ST.view : "main", regPage: 1, histPage: 1, d: null };
  el.onclick = (e) => onClick(e); el.onchange = (e) => onChange(e);
  await load(); paint();
}
async function load(which = "all") {
  const g = (p) => ST.api(p).catch(() => null);
  const [d, ladder, health] = await Promise.all([g("/api/autotune"), which === "all" || which === "ladder" ? g("/api/autotune/ladder") : ST.ladder, which === "all" ? g("/api/autotune/health?days=30") : ST.health]);
  ST.d = d; ST.ladder = ladder; ST.health = health;
  if (ST.view === "params") ST.reg = await g("/api/autotune/registry");
  if (ST.view === "history") ST.hist = await g(`/api/autotune/history?page=${ST.histPage}&per=${HIST_PAGE}`);
  refreshAutotuneBadge(ST.api);
}
async function reload() { await load("ladder"); paint(); }

const seg = (name, cur, opts) => `<div class="at-seg" role="group">${opts.map(([v, t]) => `<button type="button" data-at-set="${name}" data-v="${esc(v)}" class="${String(cur) === String(v) ? "on" : ""}" aria-pressed="${String(cur) === String(v)}">${esc(t)}</button>`).join("")}</div>`;
const sel = (name, cur, opts) => `<select data-at-field="${name}">${opts.map(([v, t]) => `<option value="${esc(v)}"${String(cur) === String(v) ? " selected" : ""}>${esc(t)}</option>`).join("")}</select>`;
const pct = (v) => (v == null ? "—" : `${Math.round(v * 100)}%`);

function paint() {
  const { d } = ST, el = ST.el;
  if (!d) { el.innerHTML = `<div class="at-empty"><h4>${L("Autotune no está disponible", "Autotune is not available")}</h4><p class="hint">${L("No hay disco con permiso de escritura para guardar su historial, o el servidor no responde.", "There is no writable disk to keep its history, or the server is not responding.")}</p></div>`; return; }
  const inboxN = (d.inbox || []).length;
  const tabs = [["main", L("Ajustes", "Settings")], ["inbox", `${L("Bandeja", "Inbox")}${inboxN ? ` <b class="at-n">${inboxN}</b>` : ""}`], ["params", L("Parámetros", "Parameters")], ["history", L("Historial", "History")]];
  el.innerHTML = `<div class="at-head"><h3 class="set-card-h"><span>${L("Autotune: Maestro se afina con el uso", "Autotune: Maestro tunes itself from use")}</span></h3>
    <div class="at-head-r">${ST.health && ST.health.series && ST.health.series.length > 1 ? `<span class="at-spark" title="${L("Goodput, últimos 30 días", "Goodput, last 30 days")}">${spark(ST.health.series.map((s) => s.goodput), { w: 110, h: 22 })}<small>${L("Goodput 30 d", "Goodput 30 d")}</small></span>` : ""}</div></div>
    <nav class="subtabs at-tabs">${tabs.map(([k, t]) => `<button type="button" data-at-view="${k}" class="${ST.view === k ? "on" : ""}">${t}</button>`).join("")}</nav>
    <div class="at-view">${ST.view === "main" ? mainView() : ST.view === "inbox" ? inboxView() : ST.view === "params" ? paramsView() : historyView()}</div>`;
}

function runText(d) {
  const S = d.settings, n = d.next_run || {};
  const rule = { requests: L(`cada ${S.run_every_n} peticiones`, `every ${S.run_every_n} requests`), daily: L("una vez al día", "once a day"), weekly: L("una vez a la semana", "once a week"), manual: L("solo a mano", "manual only") }[S.run_every];
  const gap = S.run_every === "manual" ? "" : L(` · como mucho cada ${S.min_hours_between_runs} h`, ` · at most every ${S.min_hours_between_runs} h`);
  let next = "—";
  if (S.mode === "off") next = L("apagado", "off");
  else if (n.kind === "requests") next = n.after_new_requests ? L(`en ~${n.after_new_requests} peticiones`, `in ~${n.after_new_requests} requests`) : L("en cuanto haya margen", "as soon as the gap allows");
  else if (n.ts) next = whenText(n.ts);
  else if (n.kind === "manual") next = L("al pulsar Ejecutar ahora", "when you press Run now");
  const lr = d.last_run;
  const last = lr ? (lr.status === "skipped" ? L(`${ago(lr.ts)} · omitida: ${lr.skipped || "sin datos nuevos"} (0 tokens)`, `${ago(lr.ts)} · skipped: ${lr.skipped || "no new data"} (0 tokens)`)
    : L(`${ago(lr.ts)} · candidatos: ${lr.candidates}, propuestos: ${lr.proposed}`, `${ago(lr.ts)} · candidates: ${lr.candidates}, proposed: ${lr.proposed}`)) : L("todavía no se ha ejecutado", "not run yet");
  return { rule: rule + gap, next, last };
}

function mainView() {
  const { d, ladder } = ST, S = d.settings, risk = RISK(), r = runText(d);
  const mutes = d.muted || [];
  const np = ladder && ladder.next_phase;
  const targets = S.phase_targets || [10, 25, 40, 60];
  const modeHint = { off: L("No se ejecuta nada.", "Nothing runs."), approval: L("Nada cambia hasta que pulses Aprobar.", "Nothing changes until you press Approve."), automatic: L("Solo lo de riesgo bajo se aplica solo; lo demás pide aprobación.", "Only low-risk changes apply on their own; the rest needs approval.") }[S.mode];
  return `<div class="at-grid">
   <div class="at-col">
    <div class="at-row2">
      <div class="at-field"><label>${L("Modo", "Mode")}</label>${seg("mode", S.mode, [["off", L("Apagado", "Off")], ["approval", L("Aprobación", "Approval")], ["automatic", L("Automático", "Automatic")]])}<small class="hint">${esc(modeHint)}</small></div>
      <div class="at-field"><label>${L("Revisor LLM", "LLM reviewer")}</label>${sel("llm", S.llm, [["off", L("Apagado (solo reglas)", "Off (rules only)")], ["local", L("Modelo local", "Local model")], ["haiku", L("Local, luego Haiku", "Local, then Haiku")]])}
        <small class="hint">${d.llm_available ? L("Solo ve agregados: nunca tu chat ni tu código.", "It only sees aggregates: never your chat or code.") : L("No hay modelo disponible: solo reglas.", "No model available: rules only.")}</small></div>
    </div>
    <div class="at-block"><div class="at-block-h"><span>${L("Interrupciones", "Interruptions")}</span>${seg("notify", S.notify, [["silent", L("Silencioso", "Silent")], ["balanced", L("Equilibrado", "Balanced")], ["detailed", L("Detallado", "Detailed")]])}</div>
      <div class="at-pills">
        <label>${L("Tarjeta desde riesgo", "Card from risk")} ${sel("card_min_risk", S.card_min_risk, [["low", risk.low], ["medium", risk.medium], ["high", risk.high]])}</label>
        <label>${L("Tarjetas por día", "Cards per day")} <input type="number" min="0" max="20" data-at-field="max_cards_per_day" value="${esc(S.max_cards_per_day)}"></label>
        <label>${L("Veredictos", "Verdicts")} ${sel("notify_verdicts", S.notify_verdicts, [["none", L("Ninguno", "None")], ["reverts_only", L("Solo reversiones", "Reverts only")], ["all", L("Todos", "All")]])}</label>
        <label class="at-tgl"><input type="checkbox" data-at-field="quiet_moments_only" ${S.quiet_moments_only ? "checked" : ""}> ${L("Solo en momentos tranquilos", "Only at quiet moments")}</label>
      </div>
      <div class="at-muted"><small class="hint">${L("Silenciado", "Muted")}:</small> ${mutes.length ? mutes.map((m) => `<span class="at-mchip">${esc(m.target)}${m.until ? ` · ${esc(whenText(m.until))}` : ` · ${L("siempre", "forever")}`}<button type="button" data-at-unmute="${esc(m.target)}" aria-label="${L("Quitar", "Remove")}" title="${L("Quitar", "Remove")}">×</button></span>`).join(" ") : `<small class="hint">${L("nada", "nothing")}</small>`}</div>
    </div>
    <div class="at-block at-safe"><div class="at-block-h"><span>${L("Volver atrás", "Roll back")}</span></div>
      <div class="at-btns"><button type="button" data-at-undoall>${L("Deshacer todo lo de Autotune", "Undo all Autotune changes")}</button><button type="button" data-at-reset>${L("Restablecer a lo recomendado", "Reset to recommended")}</button></div>
      <small class="hint at-msg"></small></div>
   </div>
   <div class="at-col">
    <div class="at-block"><div class="at-block-h"><span>${L("Frecuencia", "Frequency")}</span><button type="button" class="primary" data-at-run ${d.running || S.mode === "off" ? "disabled" : ""}>${d.running ? L("Ejecutando…", "Running…") : L("Ejecutar ahora", "Run now")}</button></div>
      <div class="at-pills">
        <label>${L("Ejecutar", "Run")} ${sel("run_every", S.run_every, [["requests", L("cada N peticiones", "every N requests")], ["daily", L("a diario", "daily")], ["weekly", L("a la semana", "weekly")], ["manual", L("a mano", "manual")]])}</label>
        ${S.run_every === "requests" ? `<label>N <input type="number" min="5" max="1000" data-at-field="run_every_n" value="${esc(S.run_every_n)}"></label>` : ""}
        <label>${L("Mín. entre ejecuciones (h)", "Min. gap (h)")} <input type="number" min="1" max="720" data-at-field="min_hours_between_runs" value="${esc(S.min_hours_between_runs)}"></label>
      </div>
      <p class="at-lines"><span><b>${L("Regla", "Rule")}</b> ${esc(r.rule)}</span><span><b>${L("Próxima", "Next")}</b> ${esc(r.next)}</span><span><b>${L("Última", "Last")}</b> ${esc(r.last)}</span></p>
    </div>
    <div class="at-block"><div class="at-block-h"><span>${L("Objetivo de fase", "Phase target")}</span><span class="at-phase-now">${L("Fase", "Phase")} ${esc(S.phase)} · ${L("local", "local")} ${esc(d.phase_target)}%</span></div>
      ${seg("phase", S.phase, targets.map((t, i) => [i + 1, `${i + 1} · ${t}%`]))}
      <p class="at-lines"><span><b>${L("Ahora", "Now")}</b> ${L("local", "local")} ${pct(ladder && ladder.local_share)} · ${L("aceptación", "acceptance")} ${pct(ladder && ladder.acceptance)}</span>
      ${np && np.suggested ? `<span class="at-suggest">${L(`Siguiente fase sugerida: ${np.phase} (${np.target}% local).`, `Next phase suggested: ${np.phase} (${np.target}% local).`)} <button type="button" class="primary" data-at-phase="${esc(np.phase)}">${L("Aplicar", "Apply")}</button></span>`
        : `<span class="hint">${L("La fase la eliges tú; Autotune solo sugiere cuándo subir.", "You own the phase; Autotune only suggests when to move up.")}</span>`}</p>
    </div>
   </div></div>`;
}

function inboxView() {
  const d = ST.d, items = d.inbox || [], obs = d.observing || [];
  const per = 2, pages = Math.max(1, Math.ceil(items.length / per)), p = Math.min(ST.inboxPage || 1, pages);
  ST.inboxPage = p;
  return `<div class="at-inbox">${items.length ? items.slice((p - 1) * per, p * per).map(cardHTML).join("") : `<div class="at-empty"><h4>${L("Bandeja vacía", "Inbox is empty")}</h4><p class="hint">${L("Cuando Autotune encuentre algo que ajustar, aparecerá aquí para que lo apruebes o lo descartes.", "When Autotune finds something to adjust, it shows up here for you to approve or dismiss.")}</p></div>`}</div>
   ${pagerHTML("inbox", p, pages)}
   ${obs.length ? `<p class="hint at-obs-note">${L(`${obs.length} cambio(s) en observación: se pueden deshacer desde el Monitor → Autotune.`, `${obs.length} change(s) under observation: undo them from Monitor → Autotune.`)}</p>` : ""}`;
}
const pagerHTML = (name, p, pages) => `<div class="at-pager"><button type="button" data-at-page="${name}:-1" ${p <= 1 ? "disabled" : ""}>${L("Anterior", "Previous")}</button><span>${L("Página", "Page")} ${p} ${L("de", "of")} ${pages}</span><button type="button" data-at-page="${name}:1" ${p >= pages ? "disabled" : ""}>${L("Siguiente", "Next")}</button></div>`;

function paramsView() {
  const reg = ST.reg;
  if (!reg) return `<p class="hint">${L("No puedo leer el registro.", "Can't read the registry.")}</p>`;
  const list = (reg.entries || []).filter((e) => e.section !== "autotune" && e.section !== "autotune-rules" && !e.template);
  const pages = Math.max(1, Math.ceil(list.length / REG_PAGE)), p = Math.min(ST.regPage, pages); ST.regPage = p;
  return `<table class="at-reg"><thead><tr><th>${L("Parámetro", "Parameter")}</th><th>${L("Ahora", "Current")}</th><th>${L("Recomendado", "Recommended")}</th><th>${L("Riesgo", "Risk")}</th><th></th></tr></thead><tbody>
    ${list.slice((p - 1) * REG_PAGE, p * REG_PAGE).map((e) => `<tr class="${e.frozen ? "frozen" : ""}"><td><code>${esc(e.key)}</code><small class="hint">${esc(e.note || e.metric || "")}</small></td>
      <td class="${e.value !== e.recommended ? "diff" : ""}">${esc(fmtVal(e.value, e.key))}</td><td>${esc(fmtVal(e.recommended, e.key))}</td><td>${riskChip(e.risk)}</td>
      <td class="at-lock">${e.frozen ? `<span title="${L("Congelado: Autotune nunca lo cambia", "Frozen: Autotune never changes it")}">${lockIcon()} ${L("congelado", "frozen")}</span>` : e.value !== e.recommended && e.versioned ? `<button type="button" data-at-resetkey="${esc(e.key)}">${L("Recomendado", "Recommended")}</button>` : ""}</td></tr>`).join("")}</tbody></table>
    ${pagerHTML("reg", p, pages)}`;
}
const lockIcon = () => `<svg class="ico" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>`;

function historyView() {
  const h = ST.hist;
  if (!h) return `<p class="hint">${L("No puedo leer el historial.", "Can't read the history.")}</p>`;
  const pages = Math.max(1, Math.ceil((h.total || 0) / HIST_PAGE));
  return h.changes && h.changes.length ? `<div class="at-hist">${h.changes.map((c) => `<div class="at-hrow"><span class="at-ht">${esc(title(c))}</span><code>${c.key ? `${esc(fmtVal(c.from, c.key))} → ${esc(fmtVal(c.to, c.key))}` : ""}</code>${stateChip(c.state)}</div>`).join("")}</div>${pagerHTML("hist", h.page || 1, pages)}`
    : `<div class="at-empty"><h4>${L("Sin historial todavía", "No history yet")}</h4><p class="hint">${L("Cada propuesta, cambio y veredicto quedará apuntado aquí.", "Every proposal, change and verdict will be listed here.")}</p></div>`;
}

async function save(patch) {
  try { await ST.api("/api/autotune/config", patch); } catch (e) { const m = $(".at-msg", ST.el); if (m) m.textContent = e.message; }
  await load("ladder"); paint();
}
async function onClick(e) {
  const t = e.target.closest("button"); if (!t || !ST) return;
  if (t.dataset.atView) { ST.view = t.dataset.atView; await load("ladder"); return paint(); }
  if (t.dataset.atSet) { const v = t.dataset.v; return save({ [t.dataset.atSet]: /^\d+$/.test(v) ? +v : v }); }
  if (t.dataset.atPhase) return save({ phase: +t.dataset.atPhase });
  if (t.dataset.atUnmute) { await ST.api("/api/autotune/change", { action: "unmute", target: t.dataset.atUnmute }).catch(() => {}); return reload(); }
  if (t.dataset.atRun !== undefined) { t.disabled = true; await ST.api("/api/autotune/run", { force: false }).catch(() => {}); const m = () => load("ladder").then(paint); await m(); setTimeout(m, 2500); return; }
  if (t.dataset.atUndoall !== undefined || t.dataset.atReset !== undefined) {
    const undo = t.dataset.atUndoall !== undefined;
    if (!t.dataset.sure) { t.dataset.sure = "1"; t.textContent = L("¿Seguro? Pulsa otra vez", "Sure? Press again"); return; }
    try { await ST.api(undo ? "/api/autotune/undo-all" : "/api/autotune/reset", {}); await reload(); const m = $(".at-msg", ST.el); if (m) m.textContent = undo ? L("Hecho: valores de antes de Autotune restaurados (versión nueva).", "Done: pre-Autotune values restored (as a new version).") : L("Hecho: valores recomendados restaurados.", "Done: recommended values restored."); }
    catch (err) { const m = $(".at-msg", ST.el); if (m) m.textContent = err.message; }
    return;
  }
  if (t.dataset.atResetkey) { await ST.api("/api/autotune/reset", { key: t.dataset.atResetkey }).catch(() => {}); await load("ladder"); return paint(); }
  if (t.dataset.atPage) {
    const [n, dl] = t.dataset.atPage.split(":"), k = +dl;
    if (n === "reg") ST.regPage += k; else if (n === "inbox") ST.inboxPage = (ST.inboxPage || 1) + k; else if (n === "hist") { ST.histPage += k; await load("ladder"); }
    return paint();
  }
  if (t.dataset.atAct) return cardAction(ST.api, t, async () => { await load("ladder"); paint(); });
}
async function onChange(e) {
  const f = e.target.closest("[data-at-field]"); if (!f || !ST) return;
  const v = f.type === "checkbox" ? f.checked : f.type === "number" ? +f.value : f.value;
  save({ [f.dataset.atField]: v });
}
