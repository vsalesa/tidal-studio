// Aviso de audio: si cambian las salidas de sonido del ordenador (enchufas un piano USB, unos auriculares…)
// o el motor de audio se cae, Tidal Studio lo dice y ofrece «Reconectar audio», con la salida que quieras.
// La canción sigue en Tidal: en cuanto el audio vuelve, suena sola. Ver Engine.audio_state() en server/engine.py.
import { info } from "./infotip.js";
import { L } from "./i18n.js";
import { icon } from "./icons.js";

const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
let bar = null, last = null, dismissed = "", timer = null, busy = false;

function message(a) {
  const added = (a.added || []).join(", "), removed = (a.removed || []).join(", ");
  switch (a.problem) {
    case "devices-changed":
      return added
        ? L(`Ha aparecido una salida de audio nueva (${added}). Si dejas de oír la música, reconecta el audio.`, `A new audio output appeared (${added}). If the music stops, reconnect the audio.`)
        : L(`Se ha quitado una salida de audio (${removed}). Si dejas de oír la música, reconecta el audio.`, `An audio output was removed (${removed}). If the music stops, reconnect the audio.`);
    case "server-lost": return L("El motor de audio se ha parado (suele pasar al cambiar de salida de sonido).", "The audio engine stopped (this usually happens when the sound output changes).");
    case "sc-exit": return L("SuperCollider se ha cerrado y no hay sonido.", "SuperCollider closed and there is no sound.");
    case "rate-mismatch": return L("La entrada y la salida de audio van a frecuencias distintas y el motor no arranca.", "The audio input and output run at different sample rates and the engine can't start.");
    case "boot-failed": return L("El motor de audio no ha podido arrancar con esta salida de sonido.", "The audio engine couldn't start with this sound output.");
    default: return "";
  }
}

function render(a) {
  if (!bar) return;
  const key = `${a.problem}|${(a.added || []).join()}|${(a.removed || []).join()}`;
  refreshPanel(a);
  if (!a.problem || a.starting || dismissed === key || !autoPopup()) { bar.hidden = true; return; }
  const opts = [`<option value="">${L("Salida del sistema", "System output")}</option>`]
    .concat((a.devices || []).map((d) => `<option ${d === a.chosen ? "selected" : ""}>${esc(d)}</option>`)).join("");
  bar.innerHTML = `${icon("speaker", 16)} <span class="as-msg">${esc(message(a))}</span>
    ${(a.devices || []).length ? `<label class="as-out">${L("Salida", "Output")} <select>${opts}</select></label>` : ""}
    <button class="primary as-go">${L("Reconectar audio", "Reconnect audio")}</button>
    <button class="link as-no">${L("Ahora no", "Not now")}</button>`;
  bar.hidden = false;
  bar.querySelector(".as-no").onclick = () => { dismissed = key; bar.hidden = true; };
  bar.querySelector(".as-go").onclick = () => reconnect(bar.querySelector("select")?.value);
}

export async function reconnect(out) {
  if (busy || (last && last.starting && !last.problem)) return;
  busy = true;
  if (bar) bar.innerHTML = `${icon("speaker", 16)} <span class="as-msg">${L("Reconectando el audio… la canción volverá a sonar sola.", "Reconnecting audio… the song will come back on its own.")}</span>`;
  try {
    await fetch("/api/audio/restart", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(out === undefined ? {} : { out }) });
  } catch { /* el servidor se está reiniciando */ }
  setTimeout(() => { busy = false; check(); }, 6000);
}

async function check() {
  clearTimeout(timer);
  try {
    const a = await (await fetch("/api/audio")).json();
    last = a;
    if (!busy) render(a);
  } catch { /* sin servidor */ }
  timer = setTimeout(check, 4000);
}

export const audioState = () => last;

// ---- Panel de audio permanente (botón del encabezado + Ajustes): ver la salida actual, elegir otra y reiniciar el audio a mano ----
const autoPopup = () => { try { return localStorage.getItem("tidal-studio-audio-popup") !== "off"; } catch { return true; } };
let panel = null, btn = null;

function statusOf(a) {
  if (!a) return { cls: "warn", text: L("Sin datos del motor de audio", "No data from the audio engine") };
  if (a.problem) return { cls: "bad", text: message(a) };
  if (a.running && a.ready) return { cls: "ok", text: L("Audio funcionando", "Audio running") };
  if (a.running) return { cls: "warn", text: L("El motor de audio está arrancando (puede tardar un par de minutos con muchos sonidos). No lo reinicies.", "The audio engine is starting (it can take a couple of minutes with many sounds). Don't restart it.") };
  return { cls: "warn", text: L("El motor de audio está parado", "The audio engine is stopped") };
}

function panelHtml(a) {
  const st = statusOf(a), devs = (a && a.devices) || [], cur = (a && a.out) || L("Salida del sistema", "System output");
  const opts = [`<option value="">${L("Salida del sistema", "System output")}</option>`]
    .concat(devs.map((d) => `<option ${d === (a && a.chosen) ? "selected" : ""}>${esc(d)}</option>`)).join("");
  return `<div class="ap-state ${st.cls}"><span class="ap-dot"></span><span>${esc(st.text)}</span></div>
    <dl class="ap-kv"><dt>${L("Salida en uso", "Output in use")}</dt><dd>${esc(cur)}</dd>
      <dt>${L("Frecuencia", "Sample rate")}</dt><dd>${a && a.rate ? a.rate + " Hz" : "—"}</dd>
      <dt>${L("Salidas detectadas", "Outputs detected")}</dt><dd>${devs.length ? devs.map(esc).join(", ") : (a && a.starting ? L("detectando… (aparecen cuando el motor termina de arrancar)", "detecting… (they show up when the engine finishes starting)") : L("ninguna detectada todavía", "none detected yet"))}</dd>
      ${a && a.restarts > 2 ? `<dt>${L("Reinicios", "Restarts")}</dt><dd>${L(`${a.restarts} en los últimos 2 minutos: espera o revisa Diagnóstico`, `${a.restarts} in the last 2 minutes: wait or check Diagnostics`)}</dd>` : ""}</dl>
    <label class="ap-row">${L("Elegir salida", "Choose output")} <select class="ap-out">${opts}</select></label>
    <div class="ap-actions"><button class="primary ap-go" ${a && a.starting && !a.problem ? "disabled" : ""}>${L("Aplicar y reiniciar audio", "Apply and restart audio")}</button>
      <button class="ap-re" ${a && a.starting && !a.problem ? "disabled" : ""}>${L("Reiniciar sin cambiar", "Restart without changing")}</button></div>
    <div class="check-row ap-row"><label class="ap-check"><input type="checkbox" class="ap-auto" ${autoPopup() ? "checked" : ""}> ${L("Avisar si cambia la salida", "Warn on output change")}</label>${info("Te avisa solo cuando cambia la salida de sonido (auriculares, altavoces, tarjeta…).", "Warns you automatically when the sound output changes (headphones, speakers, audio card…).")}</div>
    <p class="hint">${L("La canción sigue en Tidal y suena sola cuando el audio vuelve.", "The song stays in Tidal and plays again on its own when audio is back.")}</p>`;
}

function bindPanel(root) {
  const q = (c) => root.querySelector(c);
  q(".ap-go").onclick = () => reconnect(q(".ap-out").value);
  q(".ap-re").onclick = () => reconnect(undefined);
  q(".ap-auto").onchange = (e) => { try { localStorage.setItem("tidal-studio-audio-popup", e.target.checked ? "on" : "off"); } catch { /* sin almacenamiento */ } if (!e.target.checked && bar) bar.hidden = true; };
}

function refreshPanel(a) {
  if (btn) { const st = statusOf(a); btn.dataset.state = st.cls; btn.title = L("Audio: ", "Audio: ") + st.text; }
  if (panel && panel.open && !panel.contains(document.activeElement?.closest?.("select") ? document.activeElement : null)) {
    const body = panel.querySelector(".ap-body");
    body.innerHTML = panelHtml(a); bindPanel(body);
  }
  const host = document.getElementById("audio-settings");
  if (host && host.offsetParent !== null && !host.contains(document.activeElement)) { host.innerHTML = panelHtml(a); bindPanel(host); }
}

export function openAudioPanel() {
  if (!panel) {
    panel = document.createElement("dialog");
    panel.className = "audio-panel";
    panel.innerHTML = `<h3>${icon("speaker", 18)} ${L("Salida de audio", "Audio output")}</h3><div class="ap-body"></div>
      <div class="ap-actions"><button class="ap-close">${L("Cerrar", "Close")}</button></div>`;
    document.body.appendChild(panel);
    panel.querySelector(".ap-close").onclick = () => panel.close();
  }
  const body = panel.querySelector(".ap-body");
  body.innerHTML = panelHtml(last); bindPanel(body);
  panel.showModal();
  check();
}

export function renderAudioSettings(host) { if (host) { host.innerHTML = panelHtml(last); bindPanel(host); } }

export function initAudioStatus() {
  bar = document.createElement("div");
  bar.id = "audio-bar";
  bar.className = "audio-bar";
  bar.setAttribute("role", "status");
  bar.hidden = true;
  document.body.appendChild(bar);
  btn = document.getElementById("btn-audio");
  if (btn) btn.onclick = openAudioPanel;
  check();
}
