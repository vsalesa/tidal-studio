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
