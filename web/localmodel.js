// Ajustes → Modelo local (0.28): un interruptor y un panel gráfico con el estado del modelo que entiende
// tus mensajes sin gastar tokens. Lo sirve server/localmodel.py (/api/localmodel).
import { L } from "./i18n.js";

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
let timer = null;

const STATES = {
  off: ["off", L("Desactivado", "Off")],
  missing: ["bad", L("Falta el modelo", "Model missing")],
  stopped: ["idle", L("Dormido (carga al usarlo)", "Asleep (loads on first use)")],
  loading: ["warn", L("Cargando…", "Loading…")],
  ready: ["ok", L("Listo", "Ready")],
  error: ["bad", L("Error", "Error")],
};

export function localModelHTML(s) {
  const [cls, label] = STATES[s.state] || ["idle", s.state];
  const st = s.stats || {};
  const calls = st.calls || 0;
  const bar = (n, c) => `<span class="lmod-seg ${c}" style="flex:${n}" title="${n}"></span>`;
  const bars = calls ? bar(st.ok, "ok") + bar(st.errors, "bad") + bar(st.timeouts, "warn") : `<span class="lmod-seg none" style="flex:1"></span>`;
  const kv = (k, v) => `<div class="lmod-kv"><small>${k}</small><b>${v}</b></div>`;
  return `<div class="lmod-card">
    <div class="lmod-head"><span class="lmod-dot ${cls}"></span><b>${label}</b><small>${esc(s.model_id)}</small></div>
    <div class="lmod-grid">
      ${kv(L("Tamaño", "Size"), s.model_mb ? `${s.model_mb} MB` : "—")}
      ${kv(L("Dispositivo", "Device"), esc(s.device))}
      ${kv(L("Carga", "Load time"), s.load_ms ? `${(s.load_ms / 1000).toFixed(1)} s` : "—")}
      ${kv(L("Última respuesta", "Last answer"), s.last_ms ? `${s.last_ms} ms` : "—")}
      ${kv(L("Velocidad", "Speed"), s.tokens_per_s ? `${Math.round(s.tokens_per_s)} tok/s` : "—")}
      ${kv(L("Se duerme tras", "Sleeps after"), `${Math.round((s.idle_unload_s || 0) / 60)} min`)}
    </div>
    <div class="lmod-bars">${bars}</div>
    <small class="lmod-legend">${L("Llamadas", "Calls")}: ${calls} · <span class="ok">${st.ok || 0} ${L("entendidas", "understood")}</span> · <span class="bad">${st.errors || 0} ${L("errores", "errors")}</span> · <span class="warn">${st.timeouts || 0} ${L("tiempo agotado", "timeouts")}</span></small>
    ${s.error ? `<p class="hint bad">${esc(s.error)}</p>` : ""}
    ${s.state === "missing" ? `<p class="hint">${L("No encuentro el motor o el modelo. Reinstala la app o ponlos en la carpeta models/. Mientras tanto Maestro funciona como siempre.", "I can't find the engine or the model. Reinstall the app or put them in the models/ folder. Meanwhile Maestro works as usual.")}</p>` : ""}
  </div>`;
}

export async function renderLocalModel(el, api) {
  clearTimeout(timer);
  let s;
  try { s = await api("/api/localmodel"); } catch { el.textContent = L("No puedo leer el modelo local.", "Can't read the local model."); return; }
  el.innerHTML = `<label class="check"><input type="checkbox" id="lmod-on" ${s.enabled ? "checked" : ""}> <span>${L("Entender mis mensajes con un modelo local (gratis, sin enviar nada fuera)", "Understand my messages with a local model (free, nothing leaves your computer)")}</span></label>
    <p class="hint">${L("Maestro resuelve «sube el tempo a 120» o «quita la pista 3» en el momento, sin gastar tokens. Si no está seguro, pasa al flujo normal.", "Maestro handles “set the tempo to 120” or “remove track 3” instantly, without spending tokens. When unsure, it falls back to the normal flow.")}</p>
    <div id="lmod-panel">${localModelHTML(s)}</div>`;
  el.querySelector("#lmod-on").addEventListener("change", async (e) => {
    try { s = await api("/api/localmodel", { enabled: e.target.checked }); } catch { return; }
    el.querySelector("#lmod-panel").innerHTML = localModelHTML(s);
    poll(el, api);
  });
  poll(el, api);
}

function poll(el, api) {
  clearTimeout(timer);
  timer = setTimeout(async () => {
    if (!el.isConnected || !el.closest("dialog[open]")) return;
    try { const s = await api("/api/localmodel"); el.querySelector("#lmod-panel").innerHTML = localModelHTML(s); } catch { return; }
    poll(el, api);
  }, 2500);
}
