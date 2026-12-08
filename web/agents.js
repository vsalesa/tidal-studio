// Ajustes → Agentes (0.35): la red de agentes de Maestro. Un check para encenderla (por defecto apagada), perfiles de un clic,
// motor por especialista (local, Haiku, Sonnet… con reserva), umbrales de aprendizaje y el panel de calidad con propuestas de reajuste.
// Lo sirve server/agents.py + agentquality.py (/api/agents). El Monitor reutiliza agentsQualityHTML().
import { info } from "./infotip.js";
import { L } from "./i18n.js";

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const EN = L("es", "en") === "en";
const name = (x) => (EN ? x.en : x.es);
const ENG = { local: L("Modelo local (gratis)", "Local model (free)"), haiku: "Claude Haiku", sonnet: "Claude Sonnet", opus: "Claude Opus", maestro: L("Tu modelo (Maestro)", "Your model (Maestro)") };
const LM_STATE = {
  off: L("Apagado", "Off"), missing: L("No instalado", "Not installed"), stopped: L("Dormido: carga al usarlo", "Asleep: loads on first use"),
  loading: L("Cargando…", "Loading…"), ready: L("Listo", "Ready"), error: L("Error", "Error"),
};
const localUsable = (lm) => ["ready", "stopped", "loading"].includes(lm && lm.state);
const PROF = ["balanced", "save", "quality"];
const LIGHT = { green: L("Va bien", "Doing well"), amber: L("Revisar", "Check it"), red: L("Falla mucho", "Failing"), none: L("Sin datos aún", "No data yet") };
let timer = null;

const pct = (a, b) => (b ? Math.round((100 * a) / b) : 0);

/** Barra apilada de señales de un rol: aceptadas (verde), deshechas (ámbar), quejas (rojo). */
function signalBar(s) {
  const t = s.accept + s.undo + s.complaint;
  if (!t) return `<span class="ag-bar none" title="${LIGHT.none}"></span>`;
  const seg = (n, c, tip) => (n ? `<i class="${c}" style="flex:${n}" title="${tip}: ${n}"></i>` : "");
  return `<span class="ag-bar">${seg(s.accept, "ok", L("Aceptadas", "Accepted"))}${seg(s.undo, "warn", L("Deshechas", "Undone"))}${seg(s.complaint, "bad", L("Quejas", "Complaints"))}</span>`;
}

/** El panel gráfico de calidad (Ajustes y Monitor): por rol y motor, reparto del router, comparación apagada/encendida. */
export function agentsQualityHTML(d) {
  const q = d && d.quality;
  if (!q) return `<p class="hint">${L("Sin datos de calidad todavía.", "No quality data yet.")}</p>`;
  const roleName = (id) => { const r = (d.roles || []).find((x) => x.id === id); return r ? name(r) : id === "maestro" ? "Maestro" : id; };
  const rt = q.router || {}, tot = (rt.specialist || 0) + (rt.maestro || 0);
  const cmp = q.compare || {}, off = cmp.off, on = cmp.on;
  const cmpCard = (k, c) => c ? `<div class="ag-cmp ${k}"><b>${k === "on" ? L("Red encendida", "Network on") : L("Red apagada", "Network off")}</b>
      <span>${c.n} ${L("respuestas", "answers")}</span><span>${c.tokens_per_answer ?? "—"} ${L("tokens/respuesta", "tokens/answer")}</span>
      <span>${pct(c.accept, c.accept + c.undo + c.complaint)}% ${L("aceptadas", "accepted")}</span><span>${c.undo + c.complaint} ${L("quejas/deshacer", "complaints/undo")}</span>
      ${c.free_tokens ? `<span class="ok">${c.free_tokens} ${L("tokens gratis (local)", "free tokens (local)")}</span>` : ""}</div>` : "";
  const rows = (q.roles || []).map((s) => `<div class="ag-qrow">
      <span class="ag-light ${s.status}" title="${LIGHT[s.status]}"></span><b>${esc(roleName(s.role))}</b><small>${esc(ENG[s.engine] || s.engine)}</small>
      ${signalBar(s)}<span class="ag-num">${s.n} ${L("resp.", "ans.")}</span>
      <span class="ag-num">${s.accept_rate == null ? "—" : Math.round(s.accept_rate * 100) + "%"}</span>
      <span class="ag-num ${s.escalated ? "warn" : ""}" title="${L("Veces que hubo que pasar al siguiente motor", "Times it had to move to the next engine")}">${s.escalated}↗</span>
      <span class="ag-num">${s.p50_ms ? (s.p50_ms / 1000).toFixed(1) + " s" : "—"}</span></div>`).join("");
  return `<div class="ag-quality">
    <div class="ag-split" title="${L("Quién atendió las peticiones", "Who handled the requests")}">
      <span class="ag-seg sp" style="flex:${rt.specialist || 0}">${rt.specialist || 0} ${L("especialistas", "specialists")}</span>
      <span class="ag-seg ma" style="flex:${rt.maestro || 0}">${rt.maestro || 0} Maestro</span>${tot ? "" : `<span class="ag-seg none" style="flex:1">—</span>`}
    </div>
    ${off || on ? `<div class="ag-cmps">${cmpCard("off", off)}${cmpCard("on", on)}</div>` : ""}
    <div class="ag-qhead"><span></span><b>${L("Rol", "Role")}</b><small>${L("Motor", "Engine")}</small><span>${L("Señales", "Signals")}</span><span class="ag-num">${L("Resp.", "Ans.")}</span><span class="ag-num">${L("Acept.", "Acc.")}</span><span class="ag-num">↗</span><span class="ag-num">${L("Mediana", "Median")}</span></div>
    ${rows || `<p class="hint">${L("Cuando enciendas la red y pidas cosas a Maestro, aquí verás qué rol y qué motor respondió y cómo fue.", "Once the network is on and you ask Maestro for things, you'll see here which role and engine answered and how it went.")}</p>`}
  </div>`;
}

function proposalsHTML(d) {
  const ps = d.proposals || [];
  if (!ps.length) return `<p class="hint">${L("Sin propuestas. Si un rol falla de forma repetida, Maestro te propondrá cambiarle el motor aquí; nunca lo cambia sin tu permiso.", "No proposals. If a role keeps failing, Maestro will propose changing its engine here; it never changes it without your permission.")}</p>`;
  const roleName = (id) => { const r = (d.roles || []).find((x) => x.id === id); return r ? name(r) : id; };
  return ps.map((p) => `<div class="ag-prop ${p.status}">
    <div><b>${esc(roleName(p.role))}</b>: ${esc(ENG[p.from] || p.from)} → <b>${esc(ENG[p.to] || p.to)}</b><br><small>${esc(p.reason)}</small></div>
    ${p.status === "pending" ? `<button type="button" class="ag-act primary" data-act="approve" data-id="${p.id}">${L("Aprobar", "Approve")}</button><button type="button" class="ag-act" data-act="dismiss" data-id="${p.id}">${L("Descartar", "Dismiss")}</button>`
      : p.status === "approved" ? `<span class="ok">${L("Aplicada", "Applied")}</span><button type="button" class="ag-act" data-act="revert" data-id="${p.id}">${L("Volver al anterior", "Undo")}</button>`
      : `<span class="hint">${p.status === "reverted" ? L("Revertida", "Reverted") : L("Descartada", "Dismissed")}</span>`}</div>`).join("");
}

function rolesHTML(d) {
  const quality = {};
  for (const s of (d.quality && d.quality.roles) || []) (quality[s.role] = quality[s.role] || []).push(s);
  const opt = (list, cur, blank) => (blank ? `<option value="">${blank}</option>` : "") + list.map((e) => `<option value="${e}" ${e === cur ? "selected" : ""}>${esc(ENG[e] || e)}</option>`).join("");
  const eng = d.engine_ids || [];
  return Object.entries(d.departments).map(([id, dep]) => `<div class="ag-dept"><h4>${esc(name(dep))} <small>${L("director (reglas, sin IA)", "director (rules, no AI)")}</small></h4>
    ${dep.specialists.map((sid) => {
      const r = d.roles.find((x) => x.id === sid), qs = quality[sid] || [];
      const sig = qs.reduce((a, s) => ({ accept: a.accept + s.accept, undo: a.undo + s.undo, complaint: a.complaint + s.complaint }), { accept: 0, undo: 0, complaint: 0 });
      const worst = qs.some((s) => s.status === "red") ? "red" : qs.some((s) => s.status === "amber") ? "amber" : qs.some((s) => s.status === "green") ? "green" : "none";
      const local = r.engines.includes("local") && !localUsable(d.local_model);
      return `<div class="ag-role ${r.enabled ? "" : "off"}" data-role="${sid}">
        <label class="check"><input type="checkbox" class="ag-on" ${r.enabled ? "checked" : ""}> <b>${esc(name(r))}</b></label>
        <span class="ag-light ${worst}" title="${LIGHT[worst]}"></span>${signalBar(sig)}
        <label class="ag-eng">${L("Motor", "Engine")} <select class="ag-e1">${opt(eng, r.engines[0])}</select></label>
        <label class="ag-eng">${L("Si falla", "If it fails")} <select class="ag-e2">${opt(eng, r.engines[1] || "", L("— directamente Maestro —", "— straight to Maestro —"))}</select></label>
        <button type="button" class="ag-reset" title="${L("Restablecer lo recomendado", "Reset to recommended")}">↺</button>
        ${local ? `<small class="warn">${L("El modelo local está apagado: este rol usará su siguiente motor.", "The local model is off: this role will use its next engine.")}</small>` : ""}</div>`;
    }).join("")}</div>`).join("");
}

/** Pestaña Red: el mapa de la red (router → Maestro → departamentos → especialistas) con el motor que usará cada uno ahora mismo. */
function networkHTML(d) {
  const lm = d.local_model || {}, usable = localUsable(lm), on = d.settings.enabled;
  const eff = (r) => { const e = (r.engines || []).find((x) => x !== "local" || usable); return { e: e || "maestro", skipped: (r.engines || [])[0] === "local" && !usable && !!e }; };
  const act = lm.state === "missing" ? `<button type="button" class="ag-act primary" data-act="lm-install">${L("Instalar modelo local", "Install the local model")}</button>`
    : !usable ? `<button type="button" class="ag-act primary" data-act="lm-start">${L("Iniciar modelo local", "Start the local model")}</button>` : "";
  const dot = lm.state === "ready" ? "ok" : usable ? "idle" : lm.state === "error" || lm.state === "missing" ? "bad" : "off";
  const deps = Object.values(d.departments).map((dep) => `<div class="ag-net-dep"><b>${esc(name(dep))}</b>${dep.specialists.map((sid) => {
    const r = d.roles.find((x) => x.id === sid), x = eff(r);
    return `<span class="ag-net-sp ${r.enabled ? "" : "off"}">${esc(name(r))} <i class="ag-chip ${x.e === "local" ? "sp" : "ma"}">${esc(ENG[x.e] || x.e)}${x.skipped ? " ↗" : ""}</i></span>`;
  }).join("")}</div>`).join("");
  return `<div class="ag-net ${on ? "" : "off"}">
    <div class="ag-net-state"><span class="ag-light ${on ? "green" : "none"}"></span><b>${on ? L("Red encendida", "Network on") : L("Red apagada: Maestro responde solo", "Network off: Maestro answers alone")}</b></div>
    <div class="ag-net-flow"><span>${L("Tu petición", "Your request")}</span>→<span>${L("Router (reglas, sin IA)", "Router (rules, no AI)")}</span>→<span>Maestro (${L("director", "director")})</span>→<span>${L("Departamentos", "Departments")}</span>→<span>${L("Especialistas", "Specialists")}</span></div>
    <div class="ag-net-deps">${deps}</div>
    <div class="ag-top"><span class="lmod-dot ${dot}"></span><small>${L("Modelo local", "Local model")}: <b>${esc(LM_STATE[lm.state] || lm.state || "—")}</b>${usable ? "" : " · " + L("los roles con motor local pasan al siguiente motor (↗), por ejemplo Claude", "roles with a local engine move to their next engine (↗), e.g. Claude")}</small>${act}</div></div>`;
}

function learningHTML(st) {
  const l = st.learning, num = (k, lab, min, max, step = 1, v = l[k]) => `<label>${lab} <input type="number" data-k="${k}" min="${min}" max="${max}" step="${step}" value="${v}"></label>`;
  return `<div class="ag-learn">
    <label>${L("Cuando fallan", "When they fail")} <select data-k="mode">${[["propose", L("proponer en esta bandeja", "propose in this inbox")], ["auto", L("cambiar solo y avisar", "change on its own and tell me")], ["log", L("solo registrar", "just log it")]]
      .map(([v, t]) => `<option value="${v}" ${l.mode === v ? "selected" : ""}>${t}</option>`).join("")}</select></label>
    ${num("failures_to_propose", L("Fallos consistentes para proponer", "Consistent failures to propose"), 1, 50)}
    ${num("window", L("Respuestas que se miran (ventana)", "Answers looked at (window)"), 5, 200)}
    ${num("max_proposals_per_role_week", L("Propuestas por rol y semana, como mucho", "Proposals per role per week, at most"), 1, 20)}
    ${num("attribution_confidence", L("Confianza mínima de la atribución (si no, te pregunto)", "Minimum attribution confidence (otherwise I ask)"), 0.3, 0.99, 0.05)}
    ${num("successes_to_try_local", L("Aciertos seguidos para proponer probar el modelo local", "Clean answers in a row before proposing the local model"), 3, 200)}
    <label>${L("Confianza mínima del router (si no, atiende Maestro)", "Router minimum confidence (otherwise Maestro answers)")} <input type="number" data-top="min_confidence" min="0.3" max="0.99" step="0.05" value="${st.min_confidence}"></label>
    <button type="button" class="ag-reset-all">${L("Restablecer todo a lo recomendado", "Reset everything to recommended")}</button></div>`;
}

let stab = "setup";
const STABS = () => [["setup", L("Red", "Network")], ["roles", L("Roles", "Roles")], ["quality", L("Calidad", "Quality")], ["learn", L("Aprendizaje", "Learning")]];

export function agentsHTML(d) {
  const st = d.settings, lm = d.local_model || {};
  const pane = {
    setup: `<div class="check-row"><label class="check"><input type="checkbox" id="ag-enabled" ${st.enabled ? "checked" : ""}> <span><b>${L("Red de agentes", "Agent network")}</b></span></label>${info("Un especialista por tarea, con prompt corto y, si puede, el modelo local gratis. Apagada, Maestro responde como siempre (un solo prompt). Encendida, un router sin IA elige un especialista para las peticiones claras; Maestro hace de director: planes, dudas y reserva si un especialista falla. Cada petición la atiende un solo camino.", "One specialist per task, short prompt and, when possible, the free local model. Off, Maestro answers as always (one prompt). On, a no-AI router picks a specialist for clear requests; Maestro is the director: plans, doubts and fallback if a specialist fails. Each request goes through one path only.")}</div>
    ${networkHTML(d)}
    <div class="ag-profiles">${PROF.map((p) => `<button type="button" class="ag-prof ${st.profile === p ? "on" : ""}" data-p="${p}">${esc(name(d.profiles[p]))}</button>`).join("")}<button type="button" class="ag-prof ${st.profile === "custom" ? "on" : ""}" disabled>${L("Personalizado", "Custom")}</button></div>`,
    roles: `<div id="ag-roles">${rolesHTML(d)}</div>`,
    quality: `${agentsQualityHTML(d)}`,
    learn: `<h4>${L("Propuestas de reajuste", "Adjustment proposals")}</h4><div id="ag-props">${proposalsHTML(d)}</div><h4>${L("Aprendizaje: umbrales", "Learning: thresholds")}</h4>${learningHTML(st)}`,
  };
  return `<nav class="subtabs" role="tablist">${STABS().map(([k, t]) => `<button type="button" role="tab" class="${stab === k ? "on" : ""}" data-stab="${k}">${t}</button>`).join("")}</nav>${pane[stab]}`;
}

export async function renderAgents(el, api) {
  clearTimeout(timer);
  let d;
  try { d = await api("/api/agents"); } catch { el.textContent = L("No puedo leer los agentes.", "Can't read the agents."); return; }
  const paint = () => { el.innerHTML = agentsHTML(d); };
  const save = async (body) => { try { d = await api("/api/agents/config", body); paint(); } catch { /* se queda como estaba */ } };
  paint();
  el.onchange = (e) => {
    const t = e.target, row = t.closest(".ag-role");
    if (t.id === "ag-enabled") return save({ enabled: t.checked });
    if (row) {
      const sid = row.dataset.role;
      if (t.classList.contains("ag-on")) return save({ roles: { [sid]: { enabled: t.checked } } });
      if (t.classList.contains("ag-e1") || t.classList.contains("ag-e2")) {
        const e1 = row.querySelector(".ag-e1").value, e2 = row.querySelector(".ag-e2").value;
        return save({ profile: "custom", roles: { [sid]: { engines: [e1, e2].filter(Boolean) } } });
      }
    }
    if (t.dataset.k) return save({ learning: { [t.dataset.k]: t.type === "number" ? Number(t.value) : t.value } });
    if (t.dataset.top) return save({ [t.dataset.top]: Number(t.value) });
  };
  el.onclick = async (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.dataset.stab) { stab = b.dataset.stab; return paint(); }
    try {
      if (b.classList.contains("ag-prof") && b.dataset.p) return save({ profile: b.dataset.p, apply_profile: true });
      if (b.classList.contains("ag-reset")) { d = await api("/api/agents/reset", { role: b.closest(".ag-role").dataset.role }); return paint(); }
      if (b.dataset.act === "lm-start") { b.disabled = true; await api("/api/localmodel", { enabled: true }); d = await api("/api/agents"); return paint(); }
      if (b.dataset.act === "lm-install") { const t = document.querySelector('#set-tabs [data-tab="local"]'); return t && t.click(); }
      if (b.classList.contains("ag-reset-all")) { d = await api("/api/agents/reset", {}); return paint(); }
      if (b.classList.contains("ag-act")) { d = await api("/api/agents/proposal", { id: b.dataset.id, action: b.dataset.act }); return paint(); }
    } catch { /* sin cambios */ }
  };
  timer = setTimeout(function poll() {
    if (!el.isConnected || !el.closest("dialog[open]")) return;
    if (el.contains(document.activeElement) && /INPUT|SELECT/.test(document.activeElement.tagName)) { timer = setTimeout(poll, 4000); return; }
    api("/api/agents").then((n) => { d = n; paint(); timer = setTimeout(poll, 8000); }).catch(() => {});
  }, 8000);
}

/** Chip de quién respondió (bajo la respuesta de Maestro) y de «¿te refieres a…?» cuando una queja no se sabe a quién va. */
export function agentChipHTML(a) {
  if (!a || a.who !== "specialist") return a && a.who === "maestro" ? `<span class="ag-chip ma" title="${esc(a.reason || "")}">Maestro</span>` : "";
  return `<span class="ag-chip sp" title="${L("Respondió este especialista con este motor", "This specialist answered with this engine")}">${esc(a.role)} · ${esc(ENG[a.engine] || a.engine)}${a.escalated ? " ↗" : ""}</span>`;
}
