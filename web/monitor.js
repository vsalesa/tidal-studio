// Monitor RAG (Maestro v2, release 0.14): la arquitectura por capas dibujada como un diagrama en vivo.
// Cada petición al chat ilumina su recorrido: qué capa respondió, cuánto tardó cada una, aciertos, tokens y caché.
// Debajo, los límites del enrutador (tokens, tiempo, opciones, capas activas) para ajustarlos sin tocar config.json.
import { info } from "./infotip.js";
import { agentsQualityHTML } from "./agents.js";
import { L, EN } from "./i18n.js";
import { icon } from "./icons.js";
import { SAFE_STATS } from "./safe.js";
import { mountAutotune } from "./autotune-monitor.js";
import { latencyBarHTML, latencyTableHTML, goodputHTML } from "./latency.js";

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
let api = null, data = null, sel = null, selLayer = null, timer = null, mtab = "layers";

const STATUS = {
  hit: () => L("respondió", "answered"), pass: () => L("consultada", "checked"), skip: () => L("no hizo falta", "not needed"),
  off: () => L("desactivada", "off"), error: () => L("error", "error"), blocked: () => L("bloqueó algo", "blocked something"),
  running: () => L("trabajando…", "working…"), idle: () => "—",
};
const LAYER_TIP = {
  rules: () => L("Respuestas sin IA con tus datos: «¿qué canciones mías usan güira?», «mis canciones».", "Answers without AI from your data: «which of my songs use guira?», «my songs»."),
  index: () => L("Busca en tus canciones guardadas (copia de solo lectura en SQLite) pistas relacionadas para dar contexto.", "Searches your saved songs (read-only copy in SQLite) for related tracks as context."),
  library: () => L("Lo que hay de verdad en tu ordenador: samples, instrumentos y loops.", "What's really on your computer: samples, instruments and loops."),
  skills: () => L("Conocimiento experto (skills y plugins) que encaja con la petición.", "Expert knowledge (skills and plugins) that matches the request."),
  local_model: () => L("El modelo que corre en TU equipo: entiende órdenes sencillas. No cuesta dinero: sus tokens son gratis y suman al ahorro total.", "The model running on YOUR computer: it understands simple commands. It costs no money: its tokens are free and add to the total savings."),
  llm: () => L("El modelo de IA: solo para lo creativo o ambiguo.", "The AI model: only for creative or ambiguous work."),
  schema: () => L("Formato: comprueba que el JSON de Maestro es válido (opciones, cambios…); si no, lo repara o se lo pide corregido a la IA (máx. 2 veces). Nunca verás JSON crudo.", "Format: checks Maestro's JSON is valid (options, changes…); if not, repairs it or asks the AI to fix it (max 2 times). You never see raw JSON."),
  reality: () => L("Realidad: comprueba que lo que dice Maestro existe (parámetros de Tidal/SuperDirt, rangos, enlaces solo de búsquedas reales, código bien cerrado). Lo dudoso se pide de nuevo o se corrige.", "Reality: checks what Maestro says actually exists (Tidal/SuperDirt params, ranges, links only from real searches, well-closed code). Doubtful bits are re-asked or fixed."),
  validate: () => L("Candados y límites: quita lo que toca algo bloqueado antes de que llegue a tu canción.", "Locks and limits: drops whatever touches something locked before it reaches your song."),
};

export function initMonitor(opts) {
  api = opts.api;
  const b = $("#btn-monitor");
  if (b) b.onclick = openMonitor;
  $("#monitor").addEventListener("close", () => { clearTimeout(timer); timer = null; });
  $("#monitor").addEventListener("click", onClick);
  $("#monitor").addEventListener("submit", onSave);
}

export async function openMonitor() {
  $("#monitor").showModal();
  sel = null; selLayer = null;
  await refresh(true);
}

let hist = null, histTick = 0, histSel = null, agentData = null;
async function refresh(first = false) {
  if (first || histTick++ % 8 === 0) { try { hist = await api("/api/ledger?limit=30"); } catch { /* sin registro */ } try { agentData = await api("/api/agents"); } catch { /* sin agentes */ } }
  try { data = await api("/api/monitor"); } catch { data = data || { layers: [], requests: [], summary: {} }; }
  const reqs = data.requests || [];
  if (!sel || !reqs.find((r) => r.id === sel)) sel = reqs.length ? reqs[reqs.length - 1].id : null;
  paint(first);
  clearTimeout(timer);
  if ($("#monitor").open) timer = setTimeout(refresh, 1500);
}

const fmtMs = (ms) => (ms == null ? "" : ms >= 1000 ? `${(ms / 1000).toFixed(1)} s` : `${Math.round(ms)} ms`);

function diagramSVG(req) {
  const layers = data.layers || [];
  const W = 560, boxW = 300, boxH = 58, gap = 18, x = (W - boxW) / 2, top = 56;
  const H = top + layers.length * (boxH + gap) + 64;
  const parts = [];
  // petición
  parts.push(`<g class="mn-node mn-io"><rect x="${x}" y="8" width="${boxW}" height="34" rx="10"/><text x="${W / 2}" y="30" text-anchor="middle">${esc(L("Tu petición", "Your request"))}</text></g>`);
  layers.forEach((ly, i) => {
    const y = top + i * (boxH + gap);
    const info = (req && req.layers && req.layers[ly.id]) || { status: "idle" };
    const st = info.status || "idle";
    const answered = req && req.answered_by === ly.id;
    const meta = [fmtMs(info.ms), info.hits != null ? `${info.hits} ${L("aciertos", "hits")}` : "",
      info.tokens_in || info.tokens_out ? `${info.tokens_in || 0}→${info.tokens_out || 0} tok` : "", info.cached ? `${info.cached} ${L("en caché", "cached")}` : "",
      ly.id === "skills" && info.chars ? `${info.tokens_est ? `~${fmtK(info.tokens_est)} tok` : `${fmtK(info.chars)} ${L("car.", "chars")}`}${info.whole_chars && !info.tokens_est ? ` (${L("enteras", "whole")}: ${fmtK(info.whole_chars)})` : ""}` : "",
      ly.id === "skills" && info.parents ? `+${info.parents} ${L("contexto", "context")}` : "",
      ly.id === "skills" && info.fallback ? L("búsqueda 0.20", "0.20 search") : ""].filter(Boolean).join(" · ");
    const yPrev = i === 0 ? 42 : y - gap;
    parts.push(`<line class="mn-edge mn-${st}" x1="${W / 2}" y1="${yPrev}" x2="${W / 2}" y2="${y}"/>`);
    parts.push(`<g class="mn-node mn-${st}${answered ? " mn-answer" : ""}${selLayer === ly.id ? " mn-sel" : ""}" data-layer="${ly.id}" tabindex="0">
      <rect x="${x}" y="${y}" width="${boxW}" height="${boxH}" rx="10"/>
      <text x="${x + 14}" y="${y + 19}" class="mn-name">${i + 1} · ${esc(EN ? ly.en : ly.es)}</text>
      <text x="${x + 14}" y="${y + 36}" class="mn-meta">${esc(STATUS[st] ? STATUS[st]() : st)}${meta ? " · " + esc(meta) : ""}</text>
      ${answered ? `<text x="${x + boxW - 12}" y="${y + 19}" text-anchor="end" class="mn-tag">${esc(L("respuesta", "answer"))}</text>` : ""}
      ${st !== "idle" && st !== "off" && st !== "skip" ? svgWho(ly.id, info, x + 14, y + 52) : ""}
    </g>`);
  });
  const yEnd = top + layers.length * (boxH + gap);
  parts.push(`<line class="mn-edge" x1="${W / 2}" y1="${yEnd - gap}" x2="${W / 2}" y2="${yEnd + 4}"/>`);
  parts.push(`<g class="mn-node mn-io"><rect x="${x}" y="${yEnd + 4}" width="${boxW}" height="34" rx="10"/><text x="${W / 2}" y="${yEnd + 26}" text-anchor="middle">${esc(L("Tu canción (aplicas o eliges tú)", "Your song (you apply or pick)"))}</text></g>`);
  return `<svg class="mn-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(L("Diagrama de capas de Maestro", "Maestro's layer diagram"))}">${parts.join("")}</svg>`;
}

const fmtK = (n) => (n >= 1000 ? `${(n / 1000).toFixed(n >= 10000 ? 0 : 1)}k` : String(n || 0));

// Las 3 etapas del validador de Maestro (0.35): forma → realidad → formato seguro
function stagesHTML(req) {
  const lay = (req && req.layers) || {};
  const st = (l) => (lay[l] && lay[l].status) || "idle";
  const cls = (x) => (x === "error" ? "mn-err" : x === "blocked" ? "mn-skip" : x === "pass" || x === "hit" ? "mn-hit" : "mn-off");
  const sc = lay.schema || {}, re = lay.reality || {};
  const n = (v) => v || 0;
  const chip = (title, tip, status, lines) => `<div class="mn-stage ${cls(status)}" title="${esc(tip)}"><b>${esc(title)}</b><span>${lines.map(esc).join(" · ")}</span></div>`;
  return `<div class="mn-stages"><h4>${L("Validador de Maestro", "Maestro validator")}</h4><div class="mn-stage-row">
    ${chip("1 · " + L("Forma", "Shape"), LAYER_TIP.schema(), st("schema"), [`${n(sc.retries)} ${L("reintentos", "retries")}`, sc.repaired ? L("reparado", "repaired") : L("JSON válido", "valid JSON")])}
    ${chip("2 · " + L("Realidad", "Reality"), LAYER_TIP.reality(), st("reality"), [`${n(re.params_removed)} ${L("parámetros inventados", "invented params")}`, `${n(re.clamped)} ${L("rangos ajustados", "ranges clamped")}`, `${n(re.urls_removed)} ${L("enlaces quitados", "links removed")}`, `${n(re.bad_code)} ${L("códigos rotos", "broken code")}`])}
    ${chip("3 · " + L("Formato seguro", "Safe formatting"), L("Markdown de la IA → HTML con lista blanca; todo lo demás se quita antes de pintarlo (en esta sesión del navegador).", "AI Markdown → HTML with an allowlist; everything else is stripped before rendering (this browser session)."), SAFE_STATS.rendered ? "pass" : "idle", [`${SAFE_STATS.rendered} ${L("textos saneados", "texts sanitized")}`, `${SAFE_STATS.tags} ${L("etiquetas", "tags")}`, `${SAFE_STATS.attrs} ${L("atributos", "attributes")}`, `${SAFE_STATS.links} ${L("enlaces bloqueados", "links blocked")}`])}
  </div></div>`;
}

function paint() {
  const reqs = (data.requests || []).slice().reverse();
  const req = reqs.find((r) => r.id === sel);
  const sm = data.summary || {};
  const rc = data.router || {};
  const ly = rc.layers || {};
  const det = selLayer && req ? req.layers[selLayer] : null;
  const box = $("#monitor-body");
  const TABS = [["layers", L("Capas", "Layers")], ["trace", L("Rastro", "Trace")], ["latency", L("Latencia", "Latency")], ["hist", L("Histórico", "History")], ["agents", L("Agentes", "Agents")], ["autotune", "Autotune"], ["limits", L("Límites", "Limits")]];
  const pane = (k, html) => `<section class="mn-pane${mtab === k ? " on" : ""}" data-pane="${k}">${html}</section>`;
  box.innerHTML = `
    <nav class="mn-tabs" role="tablist">${TABS.map(([k, t]) => `<button type="button" role="tab" class="mn-tab${mtab === k ? " on" : ""}" data-mtab="${k}">${t}</button>`).join("")}</nav>
    <div class="mn-sum">
      <span><b>${sm.requests || 0}</b> ${L("peticiones", "requests")}</span>
      ${sm.savings ? `<span title="${L("Tokens que NO se enviaron al LLM entre los que se habrían enviado: skills recortadas y respuestas locales. Estimación (~)", "Tokens NOT sent to the LLM out of those that would have been sent: trimmed skills and local answers. Estimate (~)")}"><b>~${Math.round(sm.savings.share * 100)}%</b> ${L("ahorro total del LLM", "total LLM savings")}</span>` : ""}
      ${sm.savings && sm.savings.free_local_model ? `<span class="mn-free" title="${L("Tokens del modelo local: no cuestan dinero y ya están sumados al ahorro total", "Local model tokens: they cost no money and are already added to the total savings")}"><b>${fmtK(sm.savings.free_local_model)}</b> ${L("tokens gratis (modelo local)", "free tokens (local model)")}</span>` : ""}
      <span title="${L("Peticiones respondidas sin llamar a la IA (cuenta de llamadas, no es ahorro de tokens)", "Requests answered without calling the AI (a call count, not token savings)")}"><b>${sm.without_llm || 0}</b> ${L("llamadas sin LLM", "calls without the LLM")}</span>
      <span><b>${sm.tokens || 0}</b> ${L("tokens", "tokens")}</span>
      ${sm.skills_whole ? `<span title="${L("Caracteres de skills enviados frente a los que habría costado mandarlas enteras", "Skill characters sent versus what sending them whole would have cost")}"><b>${fmtK(sm.skills_chars)}</b> ${L("de skills", "of skills")} · <b>−${Math.round(sm.skills_saved * 100)}%</b> ${L("frente a enteras", "vs whole")}</span>` : ""}
      ${sm.skills_tokens_est ? `<span title="${L("Estimación (caracteres ÷ 3,6), no tokens medidos por el proveedor", "Estimate (characters ÷ 3.6), not tokens measured by the provider")}">~<b>${fmtK(sm.skills_tokens_est)}</b> ${L("tokens de skills", "skill tokens")}${sm.skills_followups ? ` · <b>${sm.skills_followups}</b> ${L("pidió más", "asked for more")}` : ""}</span>` : ""}
      ${data.knowledge && data.knowledge.available ? `<span><b>${data.knowledge.sections || 0}</b> ${L("secciones de skills indexadas", "skill sections indexed")} (${L("gen.", "gen.")} ${data.knowledge.generation || 0})</span>` : ""}
      ${data.index ? `<span><b>${data.index.songs}</b> ${L("canciones en el índice", "songs in the index")}${data.index.fts ? " (FTS5)" : ""}</span>` : ""}
    </div>
    ${pane("layers", `${latencyBarHTML(req && req.layers)}${answeredBarHTML(reqs)}
    <div class="mn-main">
      <div class="mn-list">
        <h4>${L("Últimas peticiones", "Latest requests")}</h4>
        ${reqs.length ? reqs.map((r) => `<button class="mn-req${r.id === sel ? " on" : ""}" data-req="${r.id}">
          <span class="mn-req-t">${esc(r.text || "…")}</span>
          <span class="mn-req-m">${r.done && ["rules", "index"].includes(r.answered_by) ? `<b class="mn-noai" title="${L("Resuelta sin gastar tokens de IA", "Solved without spending AI tokens")}">${L("sin IA", "no AI")}</b> · ` : ""}${r.done ? esc(fmtMs(r.total_ms)) : L("en curso…", "running…")} · ${esc(r.answered_by ? (EN ? (data.layers.find((x) => x.id === r.answered_by) || {}).en : (data.layers.find((x) => x.id === r.answered_by) || {}).es) : "—")}</span></button>`).join("")
          : `<p class="hint">${L("Escribe algo a Maestro y aquí verás por qué capas pasa.", "Write something to Maestro and you'll see which layers it goes through here.")}</p>`}
      </div>
      <div class="mn-diagram">${diagramSVG(req)}
        <div class="mn-detail">${selLayer ? `<b>${esc(EN ? (data.layers.find((x) => x.id === selLayer) || {}).en : (data.layers.find((x) => x.id === selLayer) || {}).es)}</b><p>${esc(LAYER_TIP[selLayer] ? LAYER_TIP[selLayer]() : "")}</p>
          ${det && selLayer === "skills" && (det.trace || []).length ? `<ol class="mn-trace">${det.trace.map((t) => `<li title="${esc(t.file + " · " + (t.heading || "intro"))}"><code>§${esc(t.id)}</code> <b>${esc(String(t.heading || "intro").split(" › ").pop())}</b> <small>${esc(String(t.file).split("/").pop())}${(t.parents || []).length ? ` · +${L("contexto", "context")} §${esc(t.parents.join(" §"))}` : ""}${t.tokens ? ` · ~${t.tokens} tok` : ""}</small></li>`).join("")}</ol>` : ""}
          ${det ? detailHTML(selLayer, det) : ""}
          ${det ? `<details class="mn-raw"><summary>JSON</summary><pre>${esc(JSON.stringify(det, null, 1))}</pre></details>` : ""}` : `<p class="hint">${L("Pulsa una capa para ver qué hace y el detalle de esta petición.", "Click a layer to see what it does and this request's detail.")}</p>`}</div>
      </div>
    </div>
    `)}
    ${pane("trace", stagesHTML(req) + (req ? stepsHTML(req.steps, L("Rastro de recuperación de esta petición", "Retrieval trace of this request")) || `<p class="hint">${L("Esta petición no tiene rastro (no pasó por la IA ni por las capas).", "This request has no trace (it did not go through the AI or the layers).")}</p>` : `<p class="hint">${L("Escribe algo a Maestro para ver su rastro.", "Write something to Maestro to see its trace.")}</p>`))}
    ${pane("latency", `${goodputHTML(hist && hist.goodput)}<h4>${L("Esta petición", "This request")}</h4>${latencyBarHTML(req && req.layers)}<h4>${L("Por proveedor y versión", "By provider and version")}</h4>${latencyTableHTML(hist && hist.latency)}`)}
    ${pane("hist", `${savingsHTML(sm.savings, hist && hist.savings)}${histHTML(true)}`)}
    ${pane("agents", `${agentsQualityHTML(agentData)}`)}
    ${pane("autotune", mtab === "autotune" ? `<div id="atm-slot"></div>` : "")}
    ${pane("limits", `<details class="mn-limits-box" open>
      <summary>${icon("sliders", 14)} ${L("Límites del enrutador", "Router limits")}</summary>
      <form id="mn-limits" class="mn-limits">
        <span class="check-row"><label class="check"><input type="checkbox" name="local_answers" ${rc.local_answers ? "checked" : ""}> ${L("Capa 1: sin IA", "Layer 1: no AI")}</label>${info("Responde sin IA lo que se pueda (tempo, quitar una pista, preguntas sencillas).", "Answers without AI whatever it can (tempo, removing a track, simple questions).")}</span>
        <span class="check-row"><label class="check"><input type="checkbox" name="ly_index" ${ly.index ? "checked" : ""}> ${L("Capa 2: índice", "Layer 2: index")}</label>${info("Usa el índice de canciones para encontrar ejemplos parecidos.", "Uses the song index to find similar examples.")}</span>
        <span class="check-row"><label class="check"><input type="checkbox" name="ly_library" ${ly.library ? "checked" : ""}> ${L("Capa 3: biblioteca", "Layer 3: library")}</label>${info("Lee tu biblioteca de canciones y la pasa como contexto.", "Reads your song library and passes it as context.")}</span>
        <span class="check-row"><label class="check"><input type="checkbox" name="ly_loops" ${ly.loops ? "checked" : ""}> ${L("Loops largos", "Long loops")}</label>${info("Pasa tus loops largos como contexto (gasta más tokens).", "Passes your long loops as context (uses more tokens).")}</span>
        <span class="check-row"><label class="check"><input type="checkbox" name="ly_skills" ${ly.skills ? "checked" : ""}> ${L("Capa 4: skills", "Layer 4: skills")}</label>${info("Carga las skills que encajan con tu mensaje.", "Loads the skills that match your message.")}</span>
        <label>${L("Cómo cargar las skills", "How to load skills")} <select name="skills_mode"><option value="smart" ${!["whole", "bm25"].includes(data.skills_mode) ? "selected" : ""}>${L("A la carta con índice: secciones + su contexto (0.21)", "À la carte with index: sections + their context (0.21)")}</option><option value="bm25" ${data.skills_mode === "bm25" ? "selected" : ""}>${L("A la carta sin índice (0.20)", "À la carte without index (0.20)")}</option><option value="whole" ${data.skills_mode === "whole" ? "selected" : ""}>${L("Enteras (como antes de la 0.20)", "Whole (as before 0.20)")}</option></select></label>
        <label>${L("Tokens máximos por respuesta (0 = automático)", "Max tokens per answer (0 = automatic)")} <input type="number" name="max_tokens" min="0" max="16000" step="100" value="${rc.max_tokens || 0}"></label>
        <label>${L("Opciones como mucho", "Options at most")} <input type="number" name="max_candidates" min="1" max="4" value="${rc.max_candidates || 4}"></label>
        <label>${L("Pistas de tus canciones como contexto", "Tracks from your songs as context")} <input type="number" name="index_hits" min="0" max="10" value="${rc.index_hits ?? 3}"></label>
        <label>${L("Confianza mínima de una respuesta local (0-1)", "Minimum confidence of a local answer (0-1)")} <input type="number" name="confidence" min="0" max="1" step="0.05" value="${rc.confidence ?? 0.8}"></label>
        <label>${L("Segundos sin respuesta antes de cortar la IA", "Seconds without output before cutting the AI")} <input type="number" name="ai_timeout" min="30" max="1800" step="10" value="${data.ai_timeout || 300}"></label>
        <div class="row end"><span class="hint mn-saved"></span><button class="primary" type="submit">${L("Guardar límites", "Save limits")}</button></div>
      </form>
    </details>`)}`;
  box.dataset.mt = mtab;
  if (mtab === "autotune") { const slot = box.querySelector("#atm-slot"); if (slot) mountAutotune(slot, api); }
  fitTables(box);
}

// Sin scroll: las tablas largas (latencia, histórico) se reparten en páginas ‹ 1 / 3 › con las filas que caben en la ventana.
const pgState = {};
function fitTables(box) {
  const tabs = [...box.querySelectorAll(".mn-pane.on table.mn-pg")];
  const over = () => box.scrollHeight > box.clientHeight + 1;
  tabs.forEach((t, ti) => {
    const key = (t.closest(".mn-pane").dataset.pane) + ":" + ti;
    const rows = [...t.tBodies[0].rows];
    t.nextElementSibling?.classList.contains("mn-pgbar") && t.nextElementSibling.remove();
    if (!rows.length) return;
    const st = pgState[key] || (pgState[key] = { p: 0 });
    rows.forEach((r) => { r.hidden = false; });
    const ph = document.createElement("div"); ph.className = "mn-pgbar"; ph.innerHTML = "<span>1 / 1</span>"; ph.style.visibility = "hidden"; t.after(ph);   // reserva su alto al medir
  });
  // de la última tabla a la primera: se le quitan filas hasta que la ventana deja de desbordar
  for (let ti = tabs.length - 1; ti >= 0 && over(); ti--) {
    const t = tabs[ti], rows = [...t.tBodies[0].rows]; if (!rows.length) continue;
    let size = rows.length;
    while (size > 1 && over()) { size--; rows.forEach((r, i) => { r.hidden = i >= size; }); }
    const key = t.closest(".mn-pane").dataset.pane + ":" + ti, st = pgState[key];
    const n = Math.ceil(rows.length / size); st.size = size; st.p = Math.min(st.p, n - 1);
    const draw = () => {
      rows.forEach((r, i) => { r.hidden = i < st.p * size || i >= (st.p + 1) * size; });
      let bar = t.nextElementSibling; if (!bar || !bar.classList.contains("mn-pgbar")) { bar = document.createElement("div"); bar.className = "mn-pgbar"; t.after(bar); }
      bar.style.visibility = "";
      bar.innerHTML = `<button type="button" ${st.p === 0 ? "disabled" : ""} data-mpg="-1">‹</button><span>${st.p + 1} / ${n}</span><button type="button" ${st.p >= n - 1 ? "disabled" : ""} data-mpg="1">›</button>`;
      bar.onclick = (e) => { const b = e.target.closest("[data-mpg]"); if (b) { st.p = Math.max(0, Math.min(n - 1, st.p + +b.dataset.mpg)); draw(); } };
    };
    draw();
  }
  tabs.forEach((t) => { const b = t.nextElementSibling; if (b && b.classList.contains("mn-pgbar") && !b.onclick) b.remove(); });
}

const RULES = { "my-songs": ["Lista de tus canciones", "List of your songs"], "songs-with-sound": ["Canciones que usan un sonido", "Songs that use a sound"],
  "search-songs": ["Búsqueda en tus canciones", "Search in your songs"], remember: ["Recordar una preferencia", "Remember a preference"], "save-styles": ["Guardar estilos", "Save styles"],
  "set-tempo": ["Orden exacta: tempo", "Exact command: tempo"], "delete-track": ["Orden exacta: quitar pista", "Exact command: remove track"], "set-volume": ["Orden exacta: volumen de una pista", "Exact command: track volume"],
  "set-mute": ["Orden exacta: silenciar, activar o solo", "Exact command: mute, unmute or solo"], "set-effect": ["Orden exacta: efecto de una pista", "Exact command: track effect"], "pick-option": ["Orden exacta: elegir opción", "Exact command: pick option"] };
function detailHTML(id, d) {
  const row = (k, v) => (v == null || v === "" ? "" : `<li><b>${k}</b> ${v}</li>`);
  const src = { index: L("índice de canciones", "song index"), memory: L("memoria", "memory"), command: L("orden exacta (sin IA)", "exact command (no AI)") }[d.source] || d.source;
  const rule = d.rule ? (RULES[d.rule] ? L(RULES[d.rule][0], RULES[d.rule][1]) : d.rule) : "";
  return `<ul class="mn-info">
    ${row(L("Estado", "Status"), esc(d.status || ""))}${row(L("Tiempo", "Time"), d.ms != null ? esc(fmtMs(d.ms)) : "")}
    ${row(L("Regla", "Rule"), esc(rule))}${row(L("Fuente", "Source"), esc(src || ""))}
    ${row(L("Confianza", "Confidence"), d.conf != null ? `${d.conf} (${L("mínimo", "minimum")} ${(data.router || {}).confidence ?? 0.8})` : "")}
    ${row(L("Resultados", "Results"), d.hits != null ? d.hits : "")}${row(L("Motivo", "Reason"), esc(d.reason || ""))}
    ${d.reply ? `<li><b>${L("Devolvió", "Returned")}</b><blockquote>${esc(d.reply)}</blockquote></li>` : ""}
    ${(d.found || []).length ? `<li><b>${L("Encontró", "Found")}</b><ul>${d.found.map((x) => `<li><code>${esc(x)}</code></li>`).join("")}</ul></li>` : ""}</ul>`;
}

// 0.27.2: quién respondió a las últimas peticiones (gráfico de barras apiladas)
// 0.32: ahorro en TOKENS (no en llamadas). Barra enviado vs evitado (skills recortadas + respuestas locales) y acumulado por día.
function savingsHTML(sv, led) {
  if (!sv || !(sv.sent + sv.avoided)) return "";
  const tot = sv.sent + sv.avoided, pc = (v) => (100 * v / tot).toFixed(1);
  const seg = [
    { c: "var(--accent)", n: sv.sent, t: L("Enviados al LLM (reales)", "Sent to the LLM (measured)") },
    { c: "var(--teal)", n: sv.avoided_skills, t: L("~Evitados: skills recortadas", "~Avoided: trimmed skills") },
    { c: "var(--gold)", n: sv.avoided_local, t: L("~Evitados: respuestas locales", "~Avoided: local answers") },
    { c: "#2e9d6b", n: sv.free_local_model || 0, t: L("Gratis: modelo local", "Free: local model") }];
  const days = (led && led.days) || [];
  const mx = Math.max(1, ...days.map((d) => d.cum_sent + d.cum_avoided));
  const spark = days.length > 1 ? `<div class="mn-sv-days" title="${L("Acumulado por día: enviado (abajo) y evitado (arriba)", "Cumulative per day: sent (bottom) and avoided (top)")}">${days.map((d) =>
    `<div class="mn-sv-day" title="${esc(d.day)}: ${fmtK(d.cum_sent)} ${L("enviados", "sent")} · ~${fmtK(d.cum_avoided)} ${L("evitados", "avoided")}"><i style="height:${(100 * d.cum_avoided / mx).toFixed(1)}%;background:var(--teal)"></i><i style="height:${(100 * d.cum_sent / mx).toFixed(1)}%;background:var(--accent)"></i></div>`).join("")}</div>` : "";
  return `<details class="mn-savings" open><summary>${L("Ahorro en tokens", "Token savings")}: <b>~${Math.round(sv.share * 100)}%</b></summary>
    <div class="mn-abar">${seg.filter((g) => g.n).map((g) => `<i style="width:${pc(g.n)}%;background:${g.c}" title="${esc(g.t)}: ${fmtK(g.n)}"></i>`).join("")}</div>
    <div class="mn-aleg">${seg.map((g) => `<span><b style="background:${g.c}"></b>${esc(g.t)} <strong>${fmtK(g.n)}</strong></span>`).join("")}</div>
    ${spark}
    <p class="hint">${L(`Evitado = skills enteras menos los fragmentos enviados (÷3,6 car./token) + ${sv.local_requests} respuestas locales × ${fmtK(sv.avg_llm_tokens)} tokens ${sv.avg_is_measured ? "(media real de tus respuestas con IA)" : "(valor por defecto: aún no hay respuestas con IA medidas)"}. Lo enviado son tokens reales del proveedor.`,
      `Avoided = whole skills minus the chunks sent (÷3.6 chars/token) + ${sv.local_requests} local answers × ${fmtK(sv.avg_llm_tokens)} tokens ${sv.avg_is_measured ? "(real average of your AI answers)" : "(default: no measured AI answers yet)"}. Sent is real provider tokens.`)}</p></details>`;
}

function answeredBarHTML(reqs) {
  const done = reqs.filter((r) => r.done);
  if (!done.length) return "";
  const cmd = (r) => r.answered_by === "rules" && ["command"].includes((r.layers.rules || {}).source);
  const groups = [
    { k: "cmd", n: done.filter(cmd).length, c: "var(--gold)", t: L("Orden exacta (sin IA)", "Exact command (no AI)") },
    { k: "local", n: done.filter((r) => ["rules", "index"].includes(r.answered_by) && !cmd(r)).length, c: "var(--teal)", t: L("Reglas e índice locales (sin IA)", "Local rules and index (no AI)") },
    { k: "llm", n: done.filter((r) => !["rules", "index"].includes(r.answered_by)).length, c: "var(--accent)", t: L("LLM", "LLM") }];
  const tot = done.length;
  return `<div class="mn-answered" title="${L("Quién respondió a las últimas peticiones", "Who answered the latest requests")}">
    <div class="mn-abar">${groups.filter((g) => g.n).map((g) => `<i style="width:${(100 * g.n / tot).toFixed(1)}%;background:${g.c}" title="${esc(g.t)}: ${g.n}"></i>`).join("")}</div>
    <div class="mn-aleg">${groups.map((g) => `<span><b style="background:${g.c}"></b>${esc(g.t)} <strong>${g.n}</strong></span>`).join("")}</div></div>`;
}

// 0.27.1: flujo de pasos conectados; cada caja se abre con su detalle y las secciones se abren hasta su desglose de puntuación
const flowSel = { live: { step: null, sec: null }, hist: { step: null, sec: null } };
const WHY = () => ({ scope: L("de esta canción/curso", "this song/course"), match: L("encaja con tu mensaje", "matches your message"), recent: L("reciente (nada encajaba)", "recent (nothing matched)") });

function flowNodes(steps) {
  const f = (k) => steps.find((t) => t.kind === k);
  const sk = f("skills"), mem = f("memories"), cs = f("cases"), ca = steps.filter((t) => t.kind === "cache"), llm = f("llm"), pa = f("parser"), cx = f("context");
  const out = [];
  if (pa) out.push({ w: "loc", key: "parser", cls: pa.matched ? "mn-hit" : "mn-pass", t: L("Analizador", "Parser"), s: pa.matched ? `${L("regla", "rule")} ${pa.rule || ""}` : L("ninguna regla", "no rule matched") });
  const cp = f("capability");
  if (cp) out.push({ w: cp.llm ? "llm" : "loc", tok: cp.llm ? cp.tokens_used : 0, key: "capability", cls: cp.status === "blocked" ? "mn-skip" : "mn-hit", t: L("Capacidad", "Capability"), s: `${cp.capability} · ${cp.genre} · ${cp.llm ? `${cp.tokens_used} tok` : L("0 tokens", "0 tokens")}` });
  const gw = f("gateway");
  if (gw) out.push({ w: "free", tok: (gw.tokens_in || 0) + (gw.tokens_out || 0), key: "gateway", cls: gw.accepted ? "mn-hit" : "mn-skip", t: L("Modelo local", "Local model"), s: gw.accepted ? `${(gw.contract?.intents?.[0]?.type) || "ok"} · ${gw.ms ?? "?"} ms` : (gw.error ? L("no disponible", "unavailable") : L("pasa al flujo normal", "falls back to the normal flow")) });
  if (cx) out.push({ w: "llm", key: "context", cls: "mn-pass", t: L("Contexto", "Context"), s: `${cx.tracks ?? "?"} ${L("pistas", "tracks")}${cx.bpm ? ` · ${cx.bpm} bpm` : ""}` });
  if (mem) out.push({ w: (mem.sent || []).length ? "llm" : "loc", key: "memories", cls: (mem.sent || []).length ? "mn-pass" : "mn-skip", t: L("Memorias", "Memories"), s: `${(mem.sent || []).length} ${L("de", "of")} ${mem.candidates ?? "?"}` });
  if (cs) out.push({ w: (cs.sent || []).length ? "llm" : "loc", key: "cases", cls: (cs.sent || []).length ? "mn-pass" : "mn-skip", t: L("Casos", "Cases"), s: `${(cs.sent || []).length} ${L("parecidos", "similar")}` });
  if (sk) {
    out.push({ w: "loc", key: "analysis", cls: "mn-pass", t: L("Análisis de la petición", "Query analysis"), s: `${sk.groups ?? "?"} ${L("conceptos", "concepts")} · ${sk.domain ? L("música", "music") : L("sin vocabulario musical", "no music vocabulary")}` });
    out.push({ w: "loc", key: "floor", cls: sk.below_floor ? "mn-skip" : "mn-pass", t: L("Búsqueda y suelo", "Search & floor"), s: `${sk.candidates ?? "?"} ${L("candidatas", "candidates")} · ${sk.top_score ?? 0} ${sk.below_floor || sk.floor_bypassed ? "<" : "≥"} ${sk.floor ?? ""}${sk.floor_bypassed ? " *" : ""}` });
    out.push({ w: (sk.sent || []).length ? "llm" : "loc", tok: sk.tokens_est || 0, est: true, key: "sections", cls: (sk.sent || []).length ? "mn-pass" : "mn-skip", t: L("Secciones enviadas", "Sections sent"), s: `${(sk.sent || []).length}${sk.tokens_est ? ` · ~${sk.tokens_est} tok` : ""}` });
  }
  ca.forEach((c, i) => out.push({ w: "loc", key: "cache" + i, cls: "mn-pass", t: L("Caché", "Cache"), s: `${c.name}: ${c.hits || 0}/${(c.hits || 0) + (c.misses || 0)}` }));
  if (llm) out.push({ w: "llm", tok: (llm.tokens_in || 0) + (llm.tokens_out || 0), key: "llm", cls: "mn-hit", t: "LLM", s: `${llm.tokens_in ?? "—"}→${llm.tokens_out ?? "—"} tok · ${llm.prompt_cache_reused || 0} ${L("en caché", "cached")}` });
  return out;
}

function secDetail(x, sk) {
  const ex = x.explain || {};
  const rows = [[L("BM25 del mensaje (suma por concepto)", "BM25 of the message (sum per concept)"), ex.message], [L("+ contexto de la canción (peso 0,5)", "+ song context (0.5 weight)"), ex.context]]
    .concat((ex.mult || []).map((m) => [`× ${m[0]}`, `×${m[1]}`]));
  return `<div class="mn-sec"><h5>§${esc(x.id)} · ${esc(x.skill)} · ${esc(x.heading || "intro")}</h5>
    <p class="hint">${esc(x.file)} · L${(x.lines || []).join("–")} · ~${x.tokens || "?"} tok · ${L("motivo", "reason")}: ${esc(x.reason || "match")}${(x.parents || []).length ? ` · +${L("contexto", "context")} §${esc(x.parents.join(" §"))}` : ""}</p>
    <table class="mn-tbl"><tbody>${rows.map((r) => `<tr><td>${r[0]}</td><td>${esc(r[1])}</td></tr>`).join("")}<tr><td><b>${L("Final", "Final")}</b> (${L("suelo", "floor")} ${sk.floor ?? ""})</td><td><b>${x.score}</b></td></tr></tbody></table>
    ${(sk.terms || []).length ? `<p>${(sk.terms || []).map((t) => `<span class="mn-pill">${esc(t)}</span>`).join("")}</p>` : ""}
    ${x.snippet ? `<pre class="mn-snip">${esc(x.snippet)}…</pre>` : ""}</div>`;
}

function flowDetail(key, steps, st) {
  const f = (k) => steps.find((t) => t.kind === k) || {};
  const sk = f("skills");
  const tbl = (head, rows) => `<table class="mn-tbl"><thead><tr>${head.map((h) => `<th>${h}</th>`).join("")}</tr></thead><tbody>${rows.join("")}</tbody></table>`;
  if (key === "parser") { const t = f("parser"); return `<p>${t.matched ? `${L("Regla", "Rule")} <code>${esc(t.rule)}</code> · ${L("fuente", "source")} ${esc(t.source || "")} · ${L("confianza", "confidence")} ${t.conf ?? "—"} · ${t.hits ?? 0} ${L("resultados", "results")}` : esc(t.reason || L("ninguna regla local encaja: sigue hacia las capas siguientes", "no local rule matched: it moves on to the next layers"))}</p>`; }
  if (key === "capability") {
    const c = f("capability"), ST = { complete: L("completa en local", "complete, local"), partial: L("parcial", "partial"), "partial-defaults": L("huecos con valores por defecto", "gaps with default values"), blocked: L("bloqueada", "blocked") };
    const slots = (c.slots ? Object.entries(c.slots).map(([k, v]) => `<tr><td>${esc(k)}</td><td>${(c.filled || []).includes(k) ? "IA" : L("por defecto", "default")}</td><td>${v > 0 ? "+" : ""}${v}</td></tr>`) : []);
    return `<ul class="mn-info"><li><b>${L("Capacidad", "Capability")}</b> ${esc(c.capability)}</li><li><b>${L("Género", "Genre")}</b> ${esc(c.genre)}</li><li><b>${L("Tonalidad", "Key")}</b> ${esc(c.key)}</li><li><b>${L("Estado", "Status")}</b> ${esc(ST[c.status] || c.status)}</li><li><b>${L("Pistas", "Tracks")}</b> ${esc((c.tracks || []).join(", ") || "—")}</li><li><b>${L("IA", "AI")}</b> ${c.llm ? `${c.tokens_in} → ${c.tokens_out} tok` : L("no usada", "not used")}</li></ul>
      <p>${(c.resolved || []).map((x) => `<span class="mn-pill">✓ ${esc(x)}</span>`).join("")}${(c.unresolved || []).map((x) => `<span class="mn-pill">… ${esc(x)}</span>`).join("")}</p>` +
      (slots.length ? tbl([L("Hueco", "Slot"), L("Lo escribió", "Written by"), L("Semitonos", "Semitones")], slots) : "") +
      `<p class="hint">${L("El anfitrión es dueño del resultado: la IA solo puede cambiar los huecos pedidos y dentro de ±12 semitonos.", "The host owns the result: the AI can only change the requested gaps, within ±12 semitones.")}</p>${c.reason ? `<p>${esc(c.reason)}</p>` : ""}`;
  }
  if (key === "gateway") {
    const g = f("gateway"), c = g.contract, it = (c && c.intents && c.intents[0]) || null;
    return `<ul class="mn-info"><li><b>${L("Modelo", "Model")}</b> ${esc(g.model || "—")}</li><li><b>${L("Tiempo", "Time")}</b> ${g.ms ?? "—"} ms</li><li><b>${L("Resultado", "Result")}</b> ${g.accepted ? "✓ " + L("ejecutado en local, sin LLM", "run locally, no LLM") : "✗ " + esc(g.error || g.reason || "")}</li></ul>` +
      (c ? tbl([L("Acto", "Act"), L("Intención", "Intent"), L("Argumentos", "Args"), L("Evidencia", "Evidence"), L("Confianza", "Confidence")], [`<tr><td>${esc(c.speech_act)}${c.abstain ? " · abstain" : ""}</td><td>${esc(it ? it.type : "—")}</td><td><code>${esc(it ? JSON.stringify(it.args) : "")}</code></td><td>${esc(it ? it.evidence : "")}</td><td>${it ? it.confidence : "—"}</td></tr>`]) : "") +
      `<p class="hint">${L("Solo se actúa si hay una única orden, confianza suficiente y la evidencia aparece literal en tu mensaje; si no, sigue el camino de siempre.", "It only acts on a single command with enough confidence whose evidence appears literally in your message; otherwise the usual path runs.")}</p>`;
  }
  if (key === "context") { const t = f("context"); return `<ul class="mn-info"><li><b>${L("Canción", "Song")}</b> ${esc(t.song || "—")}</li><li><b>${L("Pistas", "Tracks")}</b> ${t.tracks ?? "—"}</li><li><b>BPM</b> ${t.bpm ?? "—"}</li><li><b>${L("Estilo", "Style")}</b> ${esc(t.style || "—")}</li><li><b>${L("Paso", "Step")}</b> ${esc(t.step || "—")}</li></ul>`; }
  if (key === "memories") { const t = f("memories"); return `<p class="hint">${L("Elegidas por lo que encajan con tu mensaje, dentro de", "Picked by how well they fit your message, within")} ${t.budget_tokens} tok · ${t.candidates ?? "?"} ${L("memorias aprobadas en total", "approved memories in total")}</p>` + ((t.sent || []).length ? tbl(["#", L("Ámbito", "Scope"), L("Por qué", "Why"), L("Puntos", "Score"), L("Texto", "Text")], t.sent.map((m) => `<tr><td>${m.id}</td><td>${esc(m.scope)}</td><td>${esc(WHY()[m.why] || m.why || "")}</td><td>${m.score ?? "—"}</td><td>${esc(m.text)}</td></tr>`)) : `<p>${L("Ninguna enviada.", "None sent.")}</p>`); }
  if (key === "cases") { const t = f("cases"); return (t.sent || []).length ? tbl(["#", L("Caso", "Case"), L("Puntos", "Score")], t.sent.map((c) => `<tr><td>${c.id}</td><td>${esc(c.title)}</td><td>${c.score ?? "—"}</td></tr>`)) : `<p>${L("Ningún caso parecido.", "No similar case.")}</p>`; }
  if (key === "analysis") return `<ul class="mn-info"><li><b>${L("Vocabulario musical", "Music vocabulary")}</b> ${sk.domain ? "✓" : "✗"}</li><li><b>${L("Conceptos", "Concept groups")}</b> ${sk.groups ?? "—"}</li>
    <li><b>${L("Géneros", "Genres")}</b> ${esc((sk.genres || []).join(", ") || "—")}</li><li><b>${L("Papeles", "Roles")}</b> ${esc((sk.roles || []).join(", ") || "—")}</li><li><b>${L("Tareas", "Tasks")}</b> ${esc((sk.tasks || []).join(", ") || "—")}</li></ul>
    <p>${(sk.terms || []).map((t) => `<span class="mn-pill">${esc(t)}</span>`).join("")}</p><p class="hint">${L("Cada palabra y su traducción ES↔EN cuentan como un solo concepto.", "Each word and its ES↔EN translation count as one concept.")}</p>`;
  if (key === "floor") return `<p>${sk.candidates ?? "?"} ${L("secciones candidatas", "candidate sections")} · ${L("mejor", "best")} ${sk.top_score ?? 0} ${sk.below_floor ? `<b>&lt; ${sk.floor}</b> → ${L("no se envía texto de skills", "no skill text sent")}` : sk.floor_bypassed ? `&lt; ${sk.floor} — ${L("pero el mensaje tiene vocabulario musical, así que el suelo no se aplica", "but the message has music vocabulary, so the floor is not applied")}` : `≥ ${sk.floor} ✓`} · ${L("presupuesto", "budget")} ${sk.budget_tokens ?? "?"} tok</p>
    <h5>${L("Encontradas pero descartadas", "Found but dropped")} (${(sk.dropped || []).length})</h5>` + ((sk.dropped || []).length ? tbl(["§", L("Sección", "Section"), L("Puntos", "Score"), L("Motivo", "Reason")], sk.dropped.map((d) => `<tr class="mn-dropped"><td>${d.id}</td><td>${esc(d.skill)} · ${esc(String(d.file).split("/").pop())} › ${esc(String(d.heading).split(" › ").pop())}</td><td>${d.score}</td><td>${esc(d.reason)}</td></tr>`)) : `<p>—</p>`);
  if (key === "sections") {
    const sent = sk.sent || [], cur = sent.find((x) => String(x.id) === String(st.sec));
    return (sent.length ? tbl(["§", L("Sección", "Section"), L("Puntos", "Score"), "tok"], sent.map((x) => `<tr class="mn-secrow${cur === x ? " on" : ""}" data-sec="${esc(x.id)}" title="${L("Pulsa para ver por qué", "Click to see why")}"><td>${x.id}</td><td>${esc(x.skill)} · ${esc(String(x.file).split("/").pop())} › <b>${esc(String(x.heading || "intro").split(" › ").pop())}</b></td><td>${x.score}</td><td>${x.tokens ?? ""}</td></tr>`)) : `<p>${L("No se envió ninguna sección.", "No section was sent.")}</p>`) + (cur ? secDetail(cur, sk) : sent.length ? `<p class="hint">${L("Pulsa una sección para ver su desglose.", "Click a section for its breakdown.")}</p>` : "");
  }
  if (key.startsWith("cache")) { const c = steps.filter((t) => t.kind === "cache")[+key.slice(5)] || {}; return `<p>${esc(c.name)}: ${c.hits || 0} ${L("aciertos", "hits")} · ${c.misses || 0} ${L("fallos", "misses")}</p>`; }
  if (key === "llm") { const t = f("llm"); return `<ul class="mn-info"><li><b>${L("Llamadas", "Calls")}</b> ${t.calls}</li><li><b>${L("Tokens", "Tokens")}</b> ${t.tokens_in ?? "—"} → ${t.tokens_out ?? "—"}</li><li><b>${L("Caché de prompt", "Prompt cache")}</b> ${t.prompt_cache_reused || 0} ${L("reutilizados", "reused")} · ${t.prompt_cache_new ?? "—"} ${L("nuevos", "new")}</li>${(t.asked_more || []).length ? `<li><b>${L("Pidió más", "Asked for more")}</b> ${esc(t.asked_more.join("; "))}</li>` : ""}</ul>`; }
  return "";
}

function stepsHTML(steps, title, scope = "live") {
  if (!steps || !steps.length) return "";
  const st = flowSel[scope], nodes = flowNodes(steps);
  if (!nodes.find((n) => n.key === st.step)) st.step = (nodes.find((n) => n.key === "sections") || nodes[0] || {}).key;
  const cur = nodes.find((n) => n.key === st.step);
  const bread = [L("Petición", "Request"), cur ? cur.t : "", st.step === "sections" && st.sec ? `§${st.sec}` : ""].filter(Boolean).map((x, i, a) => (i === a.length - 1 ? `<b>${esc(x)}</b>` : esc(x))).join(" › ");
  return `<details class="mn-steps" open><summary>${title}</summary>
    <div class="mn-flow">${nodes.map((n, i) => `${i ? '<span class="mn-arrow">→</span>' : ""}<button class="mn-fbox ${n.cls}${n.key === st.step ? " sel" : ""}" data-step="${scope}:${n.key}"><span class="mn-fin"><b>${esc(n.t)}</b><small>${esc(n.s)}</small>${whoTag(n.w, n.tok, n.est)}</span></button>`).join("")}</div>
    <div class="mn-fdetail"><div class="hint">${bread}</div>${cur ? flowDetail(cur.key, steps, st) : ""}</div></details>`;
}

function svgWho(id, info, xr, y) {
  const loc = (t) => `<tspan class="mn-who-loc">● ${esc(L("sin LLM", "no LLM"))}${t}</tspan>`;
  const llm = (t) => `<tspan class="mn-who-llm">● ${esc(L("con LLM", "with LLM"))}${t}</tspan>`;
  let body;
  if (id === "llm") body = llm(info.tokens_in != null ? ` ${fmtK((info.tokens_in || 0) + (info.tokens_out || 0))} tok` : "");
  else if (id === "skills") {
    const sent = info.tokens_est || (info.chars ? Math.round(info.chars / 3.6) : 0), cut = info.whole_chars && info.chars ? Math.round((info.whole_chars - info.chars) / 3.6) : 0;
    body = (cut ? loc(` ~${fmtK(cut)}`) + "  " : "") + (sent ? llm(` ~${fmtK(sent)}`) : "");
  } else body = loc("");
  return `<text x="${xr}" y="${y}" class="mn-whotxt">${body}</text>`;
}

// 0.32: en cada caja, qué parte va CON el LLM (azul) y cuál SIN él (verde); «~» = estimado
function whoTag(w, tok, est) {
  if (!w) return "";
  const t = tok ? ` ${est ? "~" : ""}${fmtK(tok)} tok` : "";
  if (w === "free") return `<span class="mn-who mn-who-free" title="${esc(L("Modelo local: gratis, corre en tu equipo", "Local model: free, runs on your computer"))}">● ${L("modelo local (gratis)", "local model (free)")}${t}</span>`;
  return w === "llm" ? `<span class="mn-who mn-who-llm" title="${esc(L("Va en una llamada al LLM", "Goes in an LLM call"))}">● ${L("con LLM", "with LLM")}${t}</span>`
    : `<span class="mn-who mn-who-loc" title="${esc(L("Se resuelve en local, sin llamada", "Handled locally, no call"))}">● ${L("sin LLM", "no LLM")}${t}</span>`;
}

// 0.32: una columna por capa con los tokens «locales» (sin llamada) y los «enviados» (con llamada)
const TOK_LAYERS = () => [
  { k: "rules", t: L("Reglas", "Rules"), tip: L("Reglas locales", "Local rules") },
  { k: "index", t: L("Índice", "Index"), tip: L("Índice de canciones (SQLite)", "Song index (SQLite)") },
  { k: "library", t: L("Biblioteca", "Library"), tip: L("Tu biblioteca", "Your library") },
  { k: "skills", t: "Skills", tip: L("Skills: enviado y recortado", "Skills: sent and trimmed") },
  { k: "local_model", t: L("Modelo local", "Local model"), tip: L("Tokens del modelo local (gratis, corre en tu equipo)", "Local model tokens (free, runs on your computer)") },
  { k: "llm", t: "LLM", tip: L("Tokens reales de la llamada (entrada+salida)", "Real call tokens (in+out)") }];
function tokCell(c) {
  if (c && c.free) return `<span class="mn-tl-free" title="${L("Gratis: modelo local", "Free: local model")}">${fmtK(c.local)}</span>`;
  if (!c || (!c.local && !c.sent)) return "—";
  const e = c.est ? "~" : "";
  return [c.local ? `<span class="mn-tl-loc" title="${L("Local, sin llamada", "Local, no call")}">~${fmtK(c.local)}</span>` : "",
          c.sent ? `<span class="mn-tl-sent" title="${L("Enviado con llamada", "Sent with a call")}">${e}${fmtK(c.sent)}</span>` : ""].filter(Boolean).join(" ");
}

function histHTML(open) {
  const base = (hist && hist.baseline) || [], rec = (hist && hist.recent) || [];
  if (!base.length && !rec.length) return `<details class="mn-hist" ${open ? "open" : ""}><summary>${L("Histórico (registro de tokens)", "History (token ledger)")}</summary><p class="hint">${L("Aún no hay peticiones guardadas.", "No saved requests yet.")}</p></details>`;
  const n = (v) => (v == null ? "—" : v);
  return `<details class="mn-hist" ${open ? "open" : ""}><summary>${L("Histórico (registro de tokens)", "History (token ledger)")}</summary>
    <table class="mn-tbl mn-pg"><thead><tr><th>${L("Versión", "Version")}</th><th>${L("Peticiones", "Requests")}</th><th>${L("Sin IA", "Without AI")}</th><th>${L("Tokens por respuesta con IA", "Tokens per AI answer")}</th><th>${L("En caché", "Cached")}</th><th>p50</th><th>p95</th><th title="${L("Todo menos la IA (analizador, índices, FTS5). Objetivo: menos de 50 ms", "Everything but the AI (parser, indexes, FTS5). Target: under 50 ms")}">${L("p95 local", "local p95")}</th></tr></thead><tbody>
    ${base.map((b) => `<tr><td>${esc(b.version || "?")}</td><td>${b.requests}</td><td>${b.without_llm || 0}</td><td>${n(b.tokens_per_llm_request)}</td><td>${n(b.tokens_cached)}</td><td>${fmtMs(b.ms_p50) || "—"}</td><td>${fmtMs(b.ms_p95) || "—"}</td><td>${fmtMs(b.local_ms_p95) || "—"}</td></tr>`).join("")}</tbody></table>
    <table class="mn-tbl mn-pg"><thead><tr><th>${L("Petición", "Request")}</th><th>${L("Capa", "Layer")}</th><th>${L("Tiempo", "Time")}</th><th>${L("Tokens (entrada→salida)", "Tokens (in→out)")}</th><th>${L("Caché", "Cached")}</th><th title="${L("Primera señal de vida · velocidad de escritura (— = sin dato)", "First sign of life · writing speed (— = no data)")}">TTFT · tok/s</th>${TOK_LAYERS().map((x) => `<th title="${esc(x.tip)}">${esc(x.t)}</th>`).join("")}<th>${L("Versión", "Version")}</th></tr></thead><tbody>
    ${rec.map((r) => `<tr class="mn-hrow" data-hist="${esc(r.id)}" title="${L("Pulsa para ver el rastro de esta petición", "Click to see this request's trace")}"><td>${esc(r.text || "…")}</td><td>${esc(r.answered_by || "—")}</td><td>${fmtMs(r.total_ms) || "—"}</td><td>${r.tokens_in == null ? "—" : `${r.tokens_in}→${r.tokens_out || 0}`}</td><td>${n(r.cached)}</td><td>${r.ttft_ms == null ? "—" : fmtMs(r.ttft_ms)}${r.gen_ms && r.gen_out ? ` · ${Math.round(1000 * r.gen_out / r.gen_ms)}` : ""}</td>${TOK_LAYERS().map((x) => `<td class="mn-tl">${tokCell((r.by_layer || {})[x.k])}</td>`).join("")}<td>${esc(r.version || "")}</td></tr>`).join("")}</tbody></table>
    <p class="hint"><span class="mn-tl-loc">~12</span> ${L("= tokens resueltos o recortados en local, sin llamada (estimado)", "= tokens handled or trimmed locally, no call (estimate)")} · <span class="mn-tl-sent">12</span> ${L("= tokens enviados en una llamada al LLM (~ si es estimado)", "= tokens sent in an LLM call (~ if estimated)")}</p>${histSel && histSel.steps ? stepsHTML(histSel.steps, `${L("Rastro", "Trace")}: ${esc(histSel.text || "")}`, "hist") || `<p class="hint">${L("Esta petición no guardó rastro (es de una versión anterior).", "This request has no saved trace (older version).")}</p>` : ""}</details>`;
}

async function onClick(e) {
  const mt = e.target.closest("[data-mtab]");
  if (mt) { mtab = mt.dataset.mtab; return paint(); }
  const sb = e.target.closest("[data-step]");
  if (sb) { const [sc, k] = sb.dataset.step.split(":"); flowSel[sc].step = k; flowSel[sc].sec = null; return paint(); }
  const sr = e.target.closest("[data-sec]");
  if (sr) { const sc = sr.closest(".mn-hist") ? "hist" : "live"; flowSel[sc].sec = sr.dataset.sec; return paint(); }
  const h = e.target.closest("[data-hist]");
  if (h) { try { histSel = await api("/api/ledger?id=" + encodeURIComponent(h.dataset.hist)); } catch { histSel = null; } return paint(); }
  const r = e.target.closest("[data-req]");
  if (r) { sel = r.dataset.req; const rq = (data.requests || []).find((x) => x.id === sel); if (rq && rq.answered_by) selLayer = rq.answered_by; return paint(); }
  const n = e.target.closest("[data-layer]");
  if (n) { selLayer = selLayer === n.dataset.layer ? null : n.dataset.layer; return paint(); }
}

async function onSave(e) {
  if (e.target.id !== "mn-limits") return;
  e.preventDefault();
  const f = new FormData(e.target);
  const on = (k) => f.get(k) === "on";
  const router = {
    local_answers: on("local_answers"),
    layers: { index: on("ly_index"), library: on("ly_library"), loops: on("ly_loops"), skills: on("ly_skills") },
    max_tokens: +f.get("max_tokens") || 0, max_candidates: +f.get("max_candidates") || 4,
    index_hits: +f.get("index_hits") || 0, confidence: +f.get("confidence"),
  };
  try {
    await api("/api/config", { router, ai_timeout: +f.get("ai_timeout") || 300, skills_mode: f.get("skills_mode") });
    await refresh();
    const s = $("#monitor .mn-saved"); if (s) s.textContent = L("Guardado.", "Saved.");
  } catch (err) {
    const s = $("#monitor .mn-saved"); if (s) s.textContent = "Error: " + err.message;
  }
}
