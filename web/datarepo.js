// Ajustes → Repositorio privado de datos (0.31): memoria, aprendizaje, ejecuciones y prompts en TU repositorio privado
// de GitHub, para recuperarlo todo en otro ordenador. Lo sirve server/datarepo.py (/api/datarepo).
import { info } from "./infotip.js";
import { L } from "./i18n.js";

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const two = (s) => { const [es, en] = String(s || "").split("|"); return L(es, en || es); };
const AREAS = [["memory", L("Memoria", "Memory"), L("memorias, casos y estilos", "memories, cases and styles")], ["learning", L("Aprendizaje", "Learning"), L("candidatas y sus pruebas", "candidates and their evidence")],
  ["executions", L("Ejecuciones", "Executions"), L("tus peticiones al chat (puedes apagarlo)", "your chat requests (you can turn it off)")], ["prompts", L("Prompts", "Prompts"), L("versión de los módulos de prompt", "prompt module versions")]];
let preview = null;

export function dataRepoHTML(st) {
  const s = st.settings, chk = st.check, lp = st.last_push, local = st.local || {};
  const step = (cls, title, sub) => `<div class="dr-step ${cls}"><b>${title}</b><small>${sub}</small></div>`;
  const cc = !s.enabled ? "off" : !chk ? "idle" : chk.ok ? "ok" : "bad";
  const priv = step(cc, L("1 · Es privado", "1 · It is private"), !chk ? L("sin comprobar", "not checked") : chk.ok ? L("privado y con permiso ✓", "private and writable ✓") : esc(two(chk.reason)));
  const snap = step(s.enabled ? "ok" : "off", L("2 · Foto de tus datos", "2 · Snapshot of your data"), AREAS.filter(([k]) => s[k]).map(([k, n]) => `${n} ${local[k] ?? 0}`).join(" · ") || "—");
  const push = step(lp ? "ok" : s.enabled ? "idle" : "off", L("3 · Subida", "3 · Upload"), lp ? `${lp.unchanged ? L("sin cambios", "no changes") : L("subida", "pushed")} · ${new Date(lp.ts * 1000).toLocaleTimeString()}` : L("aún no", "not yet"));
  const lr = st.last_restore;
  const rest = step(lr && !lr.error ? (lr.applied ? "ok" : "warn") : "idle", L("4 · Restaurar en otro ordenador", "4 · Restore on another computer"), lr && !lr.error ? (lr.applied ? L("restaurado ✓", "restored ✓") : L("vista previa lista", "preview ready")) : L("vista previa → aplicar", "preview → apply"));
  const areaRows = AREAS.map(([k, n, d]) => {
    const ar = lr && lr.areas && lr.areas[k]; const pc = lp && lp.counts ? lp.counts[k] : undefined;
    const rem = pc !== undefined ? pc : ar ? (ar.plan ? Object.values(ar.plan).reduce((a, b) => a + b, 0) : (ar.rows ?? ar.files ?? 0)) : null;
    const here = local[k] ?? 0, max = Math.max(1, here, rem || 0);
    const stt = !s[k] ? L("omitido (desmarcado: no se sube)", "skipped (unchecked: not uploaded)") : rem === null ? L("pendiente de subir", "pending upload") : rem >= here ? L("subido ✓", "uploaded ✓") : L("pendiente de subir", "pending upload");
    return `<div class="dr-row"><span class="check-row"><label class="check"><input type="checkbox" data-dr-area="${k}" ${s[k] ? "checked" : ""}> <b>${n}</b></label>${info(d)}</span>
      <div class="dr-bars"><i class="dr-b here" style="width:${Math.round((here / max) * 100)}%"></i>${rem !== null ? `<i class="dr-b repo" style="width:${Math.round((rem / max) * 100)}%"></i>` : ""}</div><span>${here}${rem !== null ? ` / ${rem}` : ""} <em class="dr-st">${stt}</em></span></div>`;
  }).join("");
  const pv = lr && !lr.error && !lr.applied && lr.areas ? `<p class="hint">${L("Se traería", "Would bring")}: ${AREAS.map(([k, n]) => `${n} ${(lr.areas[k].plan ? Object.entries(lr.areas[k].plan).filter(([a]) => a === "pull").map(([, c]) => c)[0] || 0 : lr.areas[k].rows ?? 0)}`).join(" · ")}. ${L("Nada se borra ni se pisa.", "Nothing is deleted or overwritten.")}</p>` : "";
  return `<div class="dr-flow">${priv}<span>→</span>${snap}<span>→</span>${push}<span>→</span>${rest}</div>
    <div class="lmod-card">${areaRows}<small class="lmod-legend">${L("Ajustes y tokens: excluido por seguridad. ", "Settings and tokens: excluded for security. ")}<span class="ok">■</span> ${L("aquí", "here")} · <span class="hyb">■</span> ${L("en el repositorio", "in the repository")}</small></div>
    ${st.error ? `<p class="hint bad">${esc(two(st.error))}</p>` : ""}${pv}`;
}

export async function renderDataRepo(el, api) {
  let st;
  try { st = await api("/api/datarepo"); } catch { el.textContent = L("No puedo leer el repositorio de datos.", "Can't read the data repository."); return; }
  const draw = () => {
    const s = st.settings;
    el.innerHTML = `<p class="hint">${L("Tus memorias, lo que Maestro aprende, tus ejecuciones y la versión de sus prompts, en un repositorio PRIVADO tuyo de GitHub, para recuperarlo todo en otro ordenador. Antes de cada subida se comprueba que el repositorio es privado; si no lo es, no se sube nada. Los ajustes y los tokens nunca se suben.", "Your memories, what Maestro learns, your executions and the version of its prompts, in your own PRIVATE GitHub repository, so you can get it all back on another computer. Before every upload it checks the repository is private; if it isn't, nothing is uploaded. Settings and tokens are never uploaded.")}</p>
      <div class="check-row"><label class="check"><input type="checkbox" id="dr-on" ${s.enabled ? "checked" : ""}> <span>${L("Repositorio privado", "Private repository")}</span></label>${info("Guarda tus datos en un repositorio privado tuyo de GitHub.", "Saves your data in your own private GitHub repository.")}</div>
      <div class="row"><label><span>${L("Repositorio (usuario/repo)", "Repository (user/repo)")}</span><input id="dr-repo" value="${esc(s.repo)}" placeholder="tu-usuario/tidal-studio-datos"></label>
        <label><span>${L("Rama", "Branch")}</span><input id="dr-branch" value="${esc(s.branch)}"></label>
        <label><span>${L("Token (vacío = el de las canciones)", "Token (empty = the songs one)")}</span><input id="dr-token" type="password" placeholder="${s.has_token ? "••••" : ""}"></label></div>
      <div id="dr-panel">${dataRepoHTML(st)}</div>
      <div class="row"><button type="button" id="dr-save">${L("Guardar y comprobar", "Save and check")}</button><button type="button" id="dr-push" ${s.enabled ? "" : "disabled"}>${L("Subir ahora", "Push now")}</button>
        <button type="button" id="dr-prev" ${s.enabled ? "" : "disabled"}>${L("Restaurar: vista previa", "Restore: preview")}</button>
        <button type="button" id="dr-apply" ${s.enabled && st.last_restore && !st.last_restore.applied && !st.last_restore.error ? "" : "disabled"}>${L("Aplicar restauración", "Apply restore")}</button></div>`;
    const busy = async (b, fn) => { b.disabled = true; try { st = await fn(); } catch (e) { st.error = e.message; } draw(); };
    const form = () => ({ enabled: el.querySelector("#dr-on").checked, repo: el.querySelector("#dr-repo").value, branch: el.querySelector("#dr-branch").value, token: el.querySelector("#dr-token").value,
      ...Object.fromEntries([...el.querySelectorAll("[data-dr-area]")].map((i) => [i.dataset.drArea, i.checked])) });
    el.querySelector("#dr-save").onclick = (e) => busy(e.target, async () => { await api("/api/datarepo/settings", form()); return api("/api/datarepo/check", {}); });
    el.querySelector("#dr-push").onclick = (e) => busy(e.target, async () => { await api("/api/datarepo/settings", form()); return api("/api/datarepo/push", {}); });
    el.querySelector("#dr-prev").onclick = (e) => busy(e.target, async () => { await api("/api/datarepo/settings", form()); return api("/api/datarepo/restore", { apply: false }); });
    el.querySelector("#dr-apply").onclick = (e) => busy(e.target, () => api("/api/datarepo/restore", { apply: true }));
  };
  draw();
}

// 0.38.1 · Uso de IA de Maestro: exportar qué hizo el modelo local, Claude y las reglas, para analizar cuánto se puede pasar al local.
const PATHS = [["rules", L("Reglas (sin IA)", "Rules (no AI)"), "aix-rules"], ["local", L("Modelo local (gratis)", "Local model (free)"), "aix-local"], ["claude", L("Claude (de pago)", "Claude (paid)"), "aix-claude"]];

export function aiExportHTML(st, opt) {
  const s = st.summary, bp = s.by_path || {}, files = st.files || {}, n = s.requests;
  const bar = PATHS.map(([k, name, cls]) => { const v = bp[k]; return v ? `<i class="aix-seg ${cls}" style="width:${Math.max(2, Math.round(v.share * 100))}%" title="${esc(name)} ${v.requests}"></i>` : ""; }).join("");
  const legend = PATHS.map(([k, name, cls]) => { const v = bp[k] || { requests: 0, share: 0 }; return `<span><b class="aix-dot ${cls}"></b>${name}: ${v.requests} (${Math.round(v.share * 100)}%)</span>`; }).join("");
  const cands = (s.local_candidates || []).map((c) => `<tr><td>${esc(c.role)}</td><td>${esc(c.engine_now)}</td><td>${c.responses}</td><td>${c.accept_rate ?? "—"}</td><td>${esc(two(c.why))}</td></tr>`).join("");
  const step = (cls, t, sub) => `<div class="dr-step ${cls}"><b>${t}</b><small>${sub}</small></div>`;
  const ls = st.last_save, lp = st.last_push;
  const flow = `<div class="dr-flow">${step(n ? "ok" : "idle", L("1 · Reunir", "1 · Gather"), `${n} ${L("peticiones", "requests")} · ${s.agent_events} ${L("respuestas de agentes", "agent responses")}`)}<span>→</span>
    ${step("ok", L("2 · Limpiar", "2 · Clean"), opt.text === "none" ? L("sin texto, sin claves", "no text, no keys") : L("claves y correos fuera", "keys and emails removed"))}<span>→</span>
    ${step(ls ? "ok" : "idle", L("3 · Ficheros", "3 · Files"), ls ? esc(ls.folder.split(/[\\/]/).pop()) : `${Object.keys(files).length} ${L("ficheros", "files")}`)}<span>→</span>
    ${step(lp ? "ok" : st.repo_enabled ? "idle" : "off", L("4 · Repositorio privado", "4 · Private repo"), lp ? `${lp.unchanged ? L("sin cambios", "no changes") : L("subido", "pushed")} · ${new Date(lp.ts * 1000).toLocaleTimeString()}` : st.repo_enabled ? L("aún no", "not yet") : L("apagado arriba", "off above"))}</div>`;
  return `${flow}<div class="lmod-card"><div class="aix-bar">${bar || `<i class="aix-seg" style="width:100%"></i>`}</div><small class="lmod-legend aix-legend">${legend}</small>
    <small class="lmod-legend">${L("Tokens de Claude", "Claude tokens")}: ${(s.claude_tokens?.in || 0)} ${L("entrada", "in")} · ${(s.claude_tokens?.out || 0)} ${L("salida", "out")}</small></div>
    ${(() => { const o = s.claude_out_split || {}; if (!o.requests) return `<p class="hint">${L("Salida de Claude: código frente a texto aparecerá con las próximas respuestas.", "Claude output: code vs text will appear with the next responses.")}</p>`; const pc = Math.round((o.code_share || 0) * 100);
      return `<div class="lmod-card"><b>${L("Salida de Claude: código frente a texto", "Claude output: code vs text")}</b><div class="aix-bar"><i class="aix-seg aix-claude" style="width:${Math.max(2, pc)}%" title="${L("código", "code")}"></i><i class="aix-seg aix-rules" style="width:${Math.max(2, 100 - pc)}%" title="${L("texto", "text")}"></i></div>
      <small class="lmod-legend aix-legend"><span><b class="aix-dot aix-claude"></b>${L("Código Tidal", "Tidal code")}: ${o.code_tokens_est} (${pc}%)</span><span><b class="aix-dot aix-rules"></b>${L("Texto", "Text")}: ${o.text_tokens_est}</span><span>${L("estimado · ", "estimated · ")}${o.requests} ${L("respuestas", "responses")}</span></small></div>`; })()}
    ${(() => { const rh = Object.entries(s.rule_hits || {}); if (!rh.length) return ""; const mx = Math.max(...rh.map((x) => x[1]));
      return `<div class="lmod-card"><b>${L("Órdenes resueltas sin IA, por regla", "Orders answered without AI, by rule")}</b>${rh.map(([k, v]) => `<div class="aix-rule"><span>${esc(k)}</span><i class="aix-seg aix-local" style="width:${Math.max(4, Math.round(60 * v / mx))}%"></i><small>${v}</small></div>`).join("")}</div>`; })()}
    <h5>${L("Candidatos a pasar al modelo local", "Candidates to move to the local model")}</h5>
    ${cands ? `<table class="mn-table"><thead><tr><th>${L("Rol", "Role")}</th><th>${L("Motor ahora", "Engine now")}</th><th>${L("Respuestas", "Responses")}</th><th>${L("Aceptación", "Acceptance")}</th><th>${L("Por qué", "Why")}</th></tr></thead><tbody>${cands}</tbody></table>` : `<p class="hint">${L("Aún no hay datos suficientes (hacen falta 5 respuestas por rol).", "Not enough data yet (5 responses per role needed).")}</p>`}
    ${st.error ? `<p class="hint bad">${esc(two(st.error))}</p>` : ""}${ls ? `<p class="hint">${L("Guardado en", "Saved in")}: <code>${esc(ls.folder)}</code></p>` : ""}${lp && lp.commit_url ? `<p class="hint"><a href="${esc(lp.commit_url)}" target="_blank" rel="noopener">${L("Ver la subida en GitHub", "See the upload on GitHub")}</a></p>` : ""}`;
}

export async function renderAiExport(el, api) {
  const opt = { days: 30, text: "full" };
  let st = null;
  const load = async () => { try { st = { ...(st || {}), ...(await api(`/api/aiexport?days=${opt.days}&text=${opt.text}`)), error: "" }; } catch (e) { st = { ...(st || {}), error: e.message }; } };
  const draw = () => {
    if (!st || !st.summary) { el.textContent = L("No puedo leer el uso de IA.", "Can't read the AI usage."); return; }
    el.innerHTML = `<h4>${L("Uso de IA de Maestro", "Maestro AI usage")}</h4><p class="hint">${L("Exporta qué hizo cada vía (reglas, modelo local, Claude), con tokens, tiempos, fallos de validación y la calidad de cada rol, para decidir qué trabajo pasar al modelo local. Se puede guardar en una carpeta o subir al repositorio privado de datos (carpeta ai-usage/). Se quitan claves y correos.", "Exports what each path (rules, local model, Claude) did, with tokens, timings, validation failures and each role's quality, to decide what work to move to the local model. Save it to a folder or push it to the private data repository (ai-usage/ folder). Keys and emails are removed.")}</p>
      <div class="row"><label><span>${L("Periodo", "Period")}</span><select id="aix-days">${[7, 30, 90, 365].map((d) => `<option value="${d}" ${d === opt.days ? "selected" : ""}>${d} ${L("días", "days")}</option>`).join("")}</select></label>
        <span class="check-row"><label class="check"><input type="checkbox" id="aix-text" ${opt.text === "full" ? "checked" : ""}> <span>${L("Incluir el texto de los mensajes (limpio)", "Include message text (cleaned)")}</span></label>${info("Sin esto solo se guarda la longitud y una huella corta de cada mensaje.", "Without it only each message's length and a short fingerprint are kept.")}</span></div>
      <div id="aix-panel">${aiExportHTML(st, opt)}</div>
      <div class="row"><button type="button" id="aix-save">${L("Guardar en carpeta", "Save to folder")}</button><button type="button" id="aix-push" ${st.repo_enabled ? "" : "disabled"}>${L("Subir al repositorio privado", "Push to private repo")}</button></div>`;
    const reload = async () => { await load(); draw(); };
    el.querySelector("#aix-days").onchange = (e) => { opt.days = +e.target.value; reload(); };
    el.querySelector("#aix-text").onchange = (e) => { opt.text = e.target.checked ? "full" : "none"; reload(); };
    const act = (id, path) => { el.querySelector(id).onclick = async (e) => { e.target.disabled = true; try { const r = await api(path, { days: opt.days, text: opt.text }); await load(); if (r.error) st.error = r.error; } catch (er) { st.error = er.message; } draw(); }; };
    act("#aix-save", "/api/aiexport/save"); act("#aix-push", "/api/aiexport/push");
  };
  await load(); draw();
}
