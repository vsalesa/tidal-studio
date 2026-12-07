// Ajustes → Modelo local (0.28): un interruptor y un panel gráfico con el estado del modelo que entiende
// tus mensajes sin gastar tokens. Lo sirve server/localmodel.py (/api/localmodel).
import { info } from "./infotip.js";
import { L } from "./i18n.js";

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
let timer = null;

const STATES = {
  off: ["off", L("Desactivado", "Off")],
  missing: ["bad", L("No instalado", "Not installed")],
  stopped: ["idle", L("Dormido (carga al usarlo)", "Asleep (loads on first use)")],
  loading: ["warn", L("Cargando…", "Loading…")],
  ready: ["ok", L("Listo", "Ready")],
  error: ["bad", L("Error", "Error")],
};

const WHY = {
  metal: L("Tu Mac tiene GPU Apple (Metal): el modelo responde en milisegundos.", "Your Mac has an Apple GPU (Metal): the model answers in milliseconds."),
  vulkan: L("Tienes una GPU AMD o Intel: puede acelerar el modelo con Vulkan (opcional).", "You have an AMD or Intel GPU: it can speed the model up with Vulkan (optional)."),
  cuda: L("Tienes una GPU NVIDIA: el modelo corre rápido en ella.", "You have an NVIDIA GPU: the model runs fast on it."),
  fast_cpu: L("No hay GPU, pero tu procesador es potente: puedes probarlo.", "No GPU, but your CPU is strong: you can try it."),
  no_gpu: L("Sin GPU el modelo sería lento y le quitaría CPU al audio. Mejor déjalo apagado: Maestro funciona igual.", "Without a GPU the model would be slow and steal CPU from the audio. Better leave it off: Maestro works the same."),
  low_ram: L("Poca memoria RAM: el modelo competiría con el audio. Mejor apagado.", "Low RAM: the model would compete with the audio. Better off."),
};
const VERDICT = { enable: ["ok", L("Recomendado activarlo", "Recommended: turn it on")], optional: ["warn", L("Opcional", "Optional")], no: ["bad", L("No recomendado", "Not recommended")] };
const mb = (n) => `${Math.round(n / 1048576)} MB`;

export function setupHTML(u) {
  if (!u) return "";
  const hw = u.hardware || {}, [vc, vl] = VERDICT[u.verdict] || ["idle", ""];
  const gpu = hw.gpu === "metal" ? `Metal · ${esc(hw.gpu_name)}` : hw.gpu === "cuda" ? `NVIDIA · ${esc(hw.gpu_name)}` : hw.gpu === "vulkan" ? `Vulkan · ${esc(hw.gpu_name)}` : L("Sin GPU", "No GPU");
  const kv = (k, v) => `<div class="lmod-kv"><small>${k}</small><b>${v}</b></div>`;
  const busy = u.phase === "engine" || u.phase === "model";
  const pct = u.total ? Math.min(100, Math.round(100 * u.done / u.total)) : 0;
  const step = (ok, now, label) => `<span class="lmod-step ${ok ? "ok" : now ? "warn" : "idle"}">${ok ? "✓" : now ? "…" : "○"} ${label}</span>`;
  const inst = u.installed || {};
  const partLabel = u.part === "verify" ? L("Comprobando SHA-256…", "Verifying SHA-256…") : u.part === "install" ? L("Instalando…", "Installing…") : u.part === "engine" ? L("Descargando motor", "Downloading engine") : L("Descargando modelo", "Downloading model");
  return `<div class="lmod-card lmod-setup">
    <div class="lmod-head"><span class="lmod-dot ${vc}"></span><b>${vl}</b><small>${L("Tu equipo", "Your computer")}</small></div>
    <div class="lmod-grid">${kv("GPU", gpu)}${kv("RAM", hw.ram_gb ? `${hw.ram_gb} GB` : "—")}${kv(L("Hilos CPU", "CPU threads"), hw.cpu_threads || "—")}${kv(L("Sistema", "System"), esc(`${hw.os} ${hw.arch}`))}</div>
    <p class="hint">${WHY[u.why] || ""}</p>
    <div class="lmod-steps">${step(inst.engine, busy && u.phase === "engine", u.engine_bundled ? L("Motor (incluido)", "Engine (bundled)") : L("Motor", "Engine"))}${step(inst.model, busy && u.phase === "model", L("Modelo", "Model"))}</div>
    ${busy ? `<div class="lmod-prog"><div style="width:${pct}%"></div></div><small>${partLabel} · ${u.total ? `${mb(u.done)} / ${mb(u.total)} (${pct}%)` : ""}</small>
      <button class="lmod-cancel" type="button">${L("Cancelar", "Cancel")}</button>` : ""}
    ${!busy && inst.engine_upgrade ? `<p class="hint">${L("Hay una GPU y el motor incluido usa solo CPU: instala el motor con GPU (Vulkan) para ir más rápido.", "There is a GPU but the bundled engine is CPU-only: install the GPU (Vulkan) engine to go faster.")}</p>` : ""}
    ${!busy && (!(inst.engine && inst.model) || inst.engine_upgrade) && u.supported ? `<button class="lmod-install" type="button">${inst.engine_upgrade && inst.model ? L("Instalar motor con GPU", "Install GPU engine") : L(`Instalar (~${u.model_mb} MB, hash verificado)`, `Install (~${u.model_mb} MB, hash verified)`)}</button>` : ""}
    ${!u.supported ? `<p class="hint bad">${L("No hay motor local para este sistema.", "No local engine for this system.")}</p>` : ""}
    ${u.phase === "error" && u.error ? `<p class="hint bad">${esc(u.error)}</p>` : ""}
  </div>`;
}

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
      ${kv(L("Escribe", "Writes"), s.gen_tokens_per_s ? `${Math.round(s.gen_tokens_per_s)} tok/s` : s.tokens_per_s ? `~${Math.round(s.tokens_per_s)} tok/s` : "—")}
      ${kv(L("Lee el prompt", "Reads prompt"), s.prompt_tokens_per_s ? `${Math.round(s.prompt_tokens_per_s)} tok/s` : "—")}
      ${kv(L("Se duerme tras", "Sleeps after"), `${Math.round((s.idle_unload_s || 0) / 60)} min`)}
    </div>
    <div class="lmod-bars">${bars}</div>
    <small class="lmod-legend">${L("Llamadas", "Calls")}: ${calls} · <span class="ok">${st.ok || 0} ${L("entendidas", "understood")}</span> · <span class="bad">${st.errors || 0} ${L("errores", "errors")}</span> · <span class="warn">${st.timeouts || 0} ${L("tiempo agotado", "timeouts")}</span></small>
    ${s.error ? `<p class="hint bad">${esc(s.error)}</p>` : ""}
    ${s.state === "missing" ? `<p class="hint">${L("Falta el motor o el modelo: pulsa «Instalar» arriba y la app los descarga y comprueba. Mientras tanto Maestro funciona como siempre.", "The engine or model is missing: press “Install” above and the app downloads and verifies them. Meanwhile Maestro works as usual.")}</p>` : ""}
  </div>`;
}

export async function renderLocalModel(el, api) {
  clearTimeout(timer);
  let s;
  try { s = await api("/api/localmodel"); } catch { el.textContent = L("No puedo leer el modelo local.", "Can't read the local model."); return; }
  el.innerHTML = `<div class="check-row"><label class="check"><input type="checkbox" id="lmod-on" ${s.enabled ? "checked" : ""}> <span>${L("Usar modelo local", "Use local model")}</span></label>${info("Entiende tus mensajes con un modelo local: gratis y sin enviar nada fuera. Maestro resuelve «sube el tempo a 120» o «quita la pista 3» en el momento, sin gastar tokens. Si no está seguro, pasa al flujo normal.", "Understands your messages with a local model: free, nothing leaves your computer. Maestro handles “set the tempo to 120” or “remove track 3” instantly, without spending tokens. When unsure, it falls back to the normal flow.")}</div>
    <div class="lmod-one"><div id="lmod-setup"></div>
    <div id="lmod-panel">${localModelHTML(s)}</div></div>`;
  await refreshSetup(el, api, s);
  el.querySelector("#lmod-on").addEventListener("change", async (e) => {
    try { s = await api("/api/localmodel", { enabled: e.target.checked }); } catch { return; }
    el.querySelector("#lmod-panel").innerHTML = localModelHTML(s);
    poll(el, api);
  });
  el.addEventListener("click", async (e) => {
    const act = e.target.closest(".lmod-install") ? "install" : e.target.closest(".lmod-cancel") ? "cancel" : "";
    if (!act) return;
    try { el.querySelector("#lmod-setup").innerHTML = setupHTML(await api(`/api/localmodel/${act}`, {})); } catch { return; }
    poll(el, api);
  });
  poll(el, api);
}

function poll(el, api) {
  clearTimeout(timer);
  timer = setTimeout(async () => {
    if (!el.isConnected || !el.closest("dialog[open]")) return;
    try { const s = await api("/api/localmodel"); el.querySelector("#lmod-panel").innerHTML = localModelHTML(s); await refreshSetup(el, api, s); } catch { return; }
    poll(el, api);
  }, 1200);
}

async function refreshSetup(el, api, s) {
  const u = await api("/api/localmodel/setup");
  el.querySelector("#lmod-setup").innerHTML = setupHTML(u);
  // terminó de instalar y está activado pero aún "falta": arrancarlo sin que el usuario haga nada
  if (u.phase === "done" && s.enabled && s.state === "missing") await api("/api/localmodel", { enabled: true });
}
