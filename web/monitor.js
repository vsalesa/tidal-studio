// Monitor RAG (Maestro v2, release 0.14): la arquitectura por capas dibujada como un diagrama en vivo.
// Cada petición al chat ilumina su recorrido: qué capa respondió, cuánto tardó cada una, aciertos, tokens y caché.
// Debajo, los límites del enrutador (tokens, tiempo, opciones, capas activas) para ajustarlos sin tocar config.json.
import { L, EN } from "./i18n.js";
import { icon } from "./icons.js";

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
let api = null, data = null, sel = null, selLayer = null, timer = null;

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
  llm: () => L("El modelo de IA: solo para lo creativo o ambiguo.", "The AI model: only for creative or ambiguous work."),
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

let hist = null, histTick = 0, histSel = null;
async function refresh(first = false) {
  if (first || histTick++ % 8 === 0) { try { hist = await api("/api/ledger?limit=30"); } catch { /* sin registro */ } }
  try { data = await api("/api/monitor"); } catch { data = data || { layers: [], requests: [], summary: {} }; }
  const reqs = data.requests || [];
  if (!sel || !reqs.find((r) => r.id === sel)) sel = reqs.length ? reqs[reqs.length - 1].id : null;
  paint(first);
  clearTimeout(timer);
  if ($("#monitor").open) timer = setTimeout(refresh, 1500);
}

const fmtMs = (ms) => (ms == null ? "" : ms >= 1000 ? `${(ms / 1000).toFixed(1)} s` : `${ms} ms`);

function diagramSVG(req) {
  const layers = data.layers || [];
  const W = 560, boxW = 300, boxH = 46, gap = 18, x = (W - boxW) / 2, top = 56;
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
    </g>`);
  });
  const yEnd = top + layers.length * (boxH + gap);
  parts.push(`<line class="mn-edge" x1="${W / 2}" y1="${yEnd - gap}" x2="${W / 2}" y2="${yEnd + 4}"/>`);
  parts.push(`<g class="mn-node mn-io"><rect x="${x}" y="${yEnd + 4}" width="${boxW}" height="34" rx="10"/><text x="${W / 2}" y="${yEnd + 26}" text-anchor="middle">${esc(L("Tu canción (aplicas o eliges tú)", "Your song (you apply or pick)"))}</text></g>`);
  return `<svg class="mn-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(L("Diagrama de capas de Maestro", "Maestro's layer diagram"))}">${parts.join("")}</svg>`;
}

const fmtK = (n) => (n >= 1000 ? `${(n / 1000).toFixed(n >= 10000 ? 0 : 1)}k` : String(n || 0));

function paint() {
  const reqs = (data.requests || []).slice().reverse();
  const req = reqs.find((r) => r.id === sel);
  const sm = data.summary || {};
  const rc = data.router || {};
  const ly = rc.layers || {};
  const det = selLayer && req ? req.layers[selLayer] : null;
  const box = $("#monitor-body");
  const keepForm = box.querySelector("#mn-limits");
  const formOpen = keepForm && keepForm.closest("details")?.open;
  const histOpen = box.querySelector(".mn-hist")?.open;
  box.innerHTML = `
    <div class="mn-sum">
      <span><b>${sm.requests || 0}</b> ${L("peticiones", "requests")}</span>
      <span><b>${Math.round((sm.share_without_llm || 0) * 100)}%</b> ${L("sin LLM", "without the LLM")}</span>
      <span><b>${sm.tokens || 0}</b> ${L("tokens", "tokens")}</span>
      ${sm.skills_whole ? `<span title="${L("Caracteres de skills enviados frente a los que habría costado mandarlas enteras", "Skill characters sent versus what sending them whole would have cost")}"><b>${fmtK(sm.skills_chars)}</b> ${L("de skills", "of skills")} · <b>−${Math.round(sm.skills_saved * 100)}%</b> ${L("frente a enteras", "vs whole")}</span>` : ""}
      ${sm.skills_tokens_est ? `<span title="${L("Estimación (caracteres ÷ 3,6), no tokens medidos por el proveedor", "Estimate (characters ÷ 3.6), not tokens measured by the provider")}">~<b>${fmtK(sm.skills_tokens_est)}</b> ${L("tokens de skills", "skill tokens")}${sm.skills_followups ? ` · <b>${sm.skills_followups}</b> ${L("pidió más", "asked for more")}` : ""}</span>` : ""}
      ${data.knowledge && data.knowledge.available ? `<span><b>${data.knowledge.sections || 0}</b> ${L("secciones de skills indexadas", "skill sections indexed")} (${L("gen.", "gen.")} ${data.knowledge.generation || 0})</span>` : ""}
      ${data.index ? `<span><b>${data.index.songs}</b> ${L("canciones en el índice", "songs in the index")}${data.index.fts ? " (FTS5)" : ""}</span>` : ""}
    </div>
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
    ${req ? stepsHTML(req.steps, L("Rastro de recuperación de esta petición", "Retrieval trace of this request")) : ""}
    ${histHTML(histOpen)}
    <details class="mn-limits-box" ${formOpen ? "open" : ""}>
      <summary>${icon("sliders", 14)} ${L("Límites del enrutador", "Router limits")}</summary>
      <form id="mn-limits" class="mn-limits">
        <label class="check"><input type="checkbox" name="local_answers" ${rc.local_answers ? "checked" : ""}> ${L("Responder sin IA lo que se pueda (capa 1)", "Answer without AI whatever possible (layer 1)")}</label>
        <label class="check"><input type="checkbox" name="ly_index" ${ly.index ? "checked" : ""}> ${L("Usar el índice de canciones (capa 2)", "Use the song index (layer 2)")}</label>
        <label class="check"><input type="checkbox" name="ly_library" ${ly.library ? "checked" : ""}> ${L("Leer tu biblioteca (capa 3)", "Read your library (layer 3)")}</label>
        <label class="check"><input type="checkbox" name="ly_loops" ${ly.loops ? "checked" : ""}> ${L("Pasar tus loops largos", "Pass your long loops")}</label>
        <label class="check"><input type="checkbox" name="ly_skills" ${ly.skills ? "checked" : ""}> ${L("Cargar skills (capa 4)", "Load skills (layer 4)")}</label>
        <label>${L("Cómo cargar las skills", "How to load skills")} <select name="skills_mode"><option value="smart" ${!["whole", "bm25"].includes(data.skills_mode) ? "selected" : ""}>${L("A la carta con índice: secciones + su contexto (0.21)", "À la carte with index: sections + their context (0.21)")}</option><option value="bm25" ${data.skills_mode === "bm25" ? "selected" : ""}>${L("A la carta sin índice (0.20)", "À la carte without index (0.20)")}</option><option value="whole" ${data.skills_mode === "whole" ? "selected" : ""}>${L("Enteras (como antes de la 0.20)", "Whole (as before 0.20)")}</option></select></label>
        <label>${L("Tokens máximos por respuesta (0 = automático)", "Max tokens per answer (0 = automatic)")} <input type="number" name="max_tokens" min="0" max="16000" step="100" value="${rc.max_tokens || 0}"></label>
        <label>${L("Opciones como mucho", "Options at most")} <input type="number" name="max_candidates" min="1" max="4" value="${rc.max_candidates || 4}"></label>
        <label>${L("Pistas de tus canciones como contexto", "Tracks from your songs as context")} <input type="number" name="index_hits" min="0" max="10" value="${rc.index_hits ?? 3}"></label>
        <label>${L("Confianza mínima de una respuesta local (0-1)", "Minimum confidence of a local answer (0-1)")} <input type="number" name="confidence" min="0" max="1" step="0.05" value="${rc.confidence ?? 0.8}"></label>
        <label>${L("Segundos sin respuesta antes de cortar la IA", "Seconds without output before cutting the AI")} <input type="number" name="ai_timeout" min="30" max="1800" step="10" value="${data.ai_timeout || 300}"></label>
        <div class="row end"><span class="hint mn-saved"></span><button class="primary" type="submit">${L("Guardar límites", "Save limits")}</button></div>
      </form>
    </details>`;
}

const RULES = { "my-songs": ["Lista de tus canciones", "List of your songs"], "songs-with-sound": ["Canciones que usan un sonido", "Songs that use a sound"],
  "search-songs": ["Búsqueda en tus canciones", "Search in your songs"], remember: ["Recordar una preferencia", "Remember a preference"], "save-styles": ["Guardar estilos", "Save styles"] };
function detailHTML(id, d) {
  const row = (k, v) => (v == null || v === "" ? "" : `<li><b>${k}</b> ${v}</li>`);
  const src = { index: L("índice de canciones", "song index"), memory: L("memoria", "memory") }[d.source] || d.source;
  const rule = d.rule ? (RULES[d.rule] ? L(RULES[d.rule][0], RULES[d.rule][1]) : d.rule) : "";
  return `<ul class="mn-info">
    ${row(L("Estado", "Status"), esc(d.status || ""))}${row(L("Tiempo", "Time"), d.ms != null ? esc(fmtMs(d.ms)) : "")}
    ${row(L("Regla", "Rule"), esc(rule))}${row(L("Fuente", "Source"), esc(src || ""))}
    ${row(L("Confianza", "Confidence"), d.conf != null ? `${d.conf} (${L("mínimo", "minimum")} ${(data.router || {}).confidence ?? 0.8})` : "")}
    ${row(L("Resultados", "Results"), d.hits != null ? d.hits : "")}${row(L("Motivo", "Reason"), esc(d.reason || ""))}
    ${d.reply ? `<li><b>${L("Devolvió", "Returned")}</b><blockquote>${esc(d.reply)}</blockquote></li>` : ""}
    ${(d.found || []).length ? `<li><b>${L("Encontró", "Found")}</b><ul>${d.found.map((x) => `<li><code>${esc(x)}</code></li>`).join("")}</ul></li>` : ""}</ul>`;
}

// 0.27: qué encontró cada paso y de dónde (reglas, memorias, casos, skills, cachés, LLM), para cualquier petición
function stepsHTML(steps, title) {
  if (!steps || !steps.length) return "";
  const li = (k, v) => `<li><b>${k}</b> ${v}</li>`;
  const out = steps.map((t) => {
    if (t.kind === "parser") return li(L("Analizador", "Parser"), t.matched ? `${L("regla", "rule")} <code>${esc(t.rule || "")}</code> · ${esc(t.source || "")}${t.conf != null ? ` · ${L("confianza", "confidence")} ${t.conf}` : ""}` : esc(t.reason || L("ninguna regla encaja", "no rule matched")));
    if (t.kind === "memories") return li(L("Memorias", "Memories"), (t.sent || []).length ? `<ul>${t.sent.map((m) => `<li><code>#${m.id}</code> ${esc(m.scope)} · ${esc({ scope: L("de esta canción/curso", "this song/course"), match: L("encaja con tu mensaje", "matches your message"), recent: L("reciente (nada encajaba)", "recent (nothing matched)") }[m.why] || m.why || "")}${m.score != null ? ` · ${m.score}` : ""}<br><small>${esc(m.text)}</small></li>`).join("")}</ul>` : L("ninguna enviada", "none sent"));
    if (t.kind === "cases") return (t.sent || []).length ? li(L("Casos parecidos", "Similar cases"), `<ul>${t.sent.map((c) => `<li><code>#${c.id}</code> ${esc(c.title)}${c.score != null ? ` · ${c.score}` : ""}</li>`).join("")}</ul>`) : "";
    if (t.kind === "skills") return li("Skills", (t.sent || []).length ? `<ul>${t.sent.map((x) => `<li><code>§${esc(x.id)}</code> ${esc(x.skill)} · ${esc(String(x.file).split("/").pop())} · <b>${esc(String(x.heading || "intro").split(" › ").pop())}</b> <small>L${(x.lines || []).join("–")} · ${L("puntos", "score")} ${x.score}${x.tokens ? ` · ~${x.tokens} tok` : ""}</small></li>`).join("")}</ul>` : "") + (t.below_floor ? ` ${L("no se envió texto: la mejor coincidencia", "no text sent: best match")} (${t.top_score ?? 0}) ${L("no llega al mínimo", "is below the minimum")} (${t.floor ?? ""})` : t.top_score != null ? `<small>${L("mejor", "best")} ${t.top_score} ≥ ${t.floor}</small>` : "");
    if (t.kind === "cache") return li(L("Caché", "Cache") + ` · ${esc(t.name)}`, `${t.hits || 0} ${L("aciertos", "hits")} · ${t.misses || 0} ${L("fallos", "misses")}`);
    if (t.kind === "llm") return li("LLM", `${t.calls} ${L("llamada(s)", "call(s)")} · ${t.tokens_in ?? "—"}→${t.tokens_out ?? "—"} tok · ${L("caché de prompt", "prompt cache")}: ${t.prompt_cache_reused || 0} ${L("reutilizados", "reused")}, ${t.prompt_cache_new ?? "—"} ${L("nuevos", "new")}${(t.asked_more || []).length ? ` · ${L("pidió más", "asked for more")}: ${esc(t.asked_more.join("; "))}` : ""}`);
    return li(esc(t.kind), esc(JSON.stringify(t)));
  }).join("");
  return `<details class="mn-steps" open><summary>${title}</summary><ul class="mn-info">${out}</ul></details>`;
}

function histHTML(open) {
  const base = (hist && hist.baseline) || [], rec = (hist && hist.recent) || [];
  if (!base.length && !rec.length) return `<details class="mn-hist" ${open ? "open" : ""}><summary>${L("Histórico (registro de tokens)", "History (token ledger)")}</summary><p class="hint">${L("Aún no hay peticiones guardadas.", "No saved requests yet.")}</p></details>`;
  const n = (v) => (v == null ? "—" : v);
  return `<details class="mn-hist" ${open ? "open" : ""}><summary>${L("Histórico (registro de tokens)", "History (token ledger)")}</summary>
    <table class="mn-tbl"><thead><tr><th>${L("Versión", "Version")}</th><th>${L("Peticiones", "Requests")}</th><th>${L("Sin IA", "Without AI")}</th><th>${L("Tokens por respuesta con IA", "Tokens per AI answer")}</th><th>${L("En caché", "Cached")}</th><th>p50</th><th>p95</th><th title="${L("Todo menos la IA (analizador, índices, FTS5). Objetivo: menos de 50 ms", "Everything but the AI (parser, indexes, FTS5). Target: under 50 ms")}">${L("p95 local", "local p95")}</th></tr></thead><tbody>
    ${base.map((b) => `<tr><td>${esc(b.version || "?")}</td><td>${b.requests}</td><td>${Math.round((b.share_without_llm || 0) * 100)}%</td><td>${n(b.tokens_per_llm_request)}</td><td>${n(b.tokens_cached)}</td><td>${fmtMs(b.ms_p50) || "—"}</td><td>${fmtMs(b.ms_p95) || "—"}</td><td>${fmtMs(b.local_ms_p95) || "—"}</td></tr>`).join("")}</tbody></table>
    <table class="mn-tbl"><thead><tr><th>${L("Petición", "Request")}</th><th>${L("Capa", "Layer")}</th><th>${L("Tiempo", "Time")}</th><th>${L("Tokens (entrada→salida)", "Tokens (in→out)")}</th><th>${L("Caché", "Cached")}</th><th>${L("Versión", "Version")}</th></tr></thead><tbody>
    ${rec.map((r) => `<tr class="mn-hrow" data-hist="${esc(r.id)}" title="${L("Pulsa para ver el rastro de esta petición", "Click to see this request's trace")}"><td>${esc(r.text || "…")}</td><td>${esc(r.answered_by || "—")}</td><td>${fmtMs(r.total_ms) || "—"}</td><td>${r.tokens_in == null ? "—" : `${r.tokens_in}→${r.tokens_out || 0}`}</td><td>${n(r.cached)}</td><td>${esc(r.version || "")}</td></tr>`).join("")}</tbody></table>${histSel && histSel.steps ? stepsHTML(histSel.steps, `${L("Rastro", "Trace")}: ${esc(histSel.text || "")}`) || `<p class="hint">${L("Esta petición no guardó rastro (es de una versión anterior).", "This request has no saved trace (older version).")}</p>` : ""}</details>`;
}

async function onClick(e) {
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
