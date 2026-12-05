// 0.35 Latencia de Maestro: barra por petición (espera · razonando · escribiendo) y p50/p95 por proveedor y versión.
// Solo muestra lo MEDIDO: una llamada sin streaming no tiene primer token y se marca «sin dato», nunca un 0 inventado.
import { L } from "./i18n.js";

const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
export const ms = (v) => (v == null ? "—" : v >= 1000 ? `${(v / 1000).toFixed(1)} s` : `${Math.round(v)} ms`);
const tps = (v) => (v == null ? "—" : `${Math.round(v)} tok/s`);

// layers = capas de la petición (en vivo) o del histórico; total = ms de la capa llm
export function segments(llm) {
  if (!llm || llm.ttft_ms == null) return null;
  const total = Math.max(llm.ms || 0, llm.ttft_ms);
  const first = llm.first_text_ms != null ? Math.max(llm.first_text_ms, llm.ttft_ms) : llm.ttft_ms;
  return [{ k: "wait", ms: llm.ttft_ms, c: "var(--gold)", t: L("Espera hasta el primer signo de vida", "Wait until the first sign of life") },
          { k: "think", ms: first - llm.ttft_ms, c: "var(--plum)", t: L("Razonando (aún sin texto)", "Reasoning (no text yet)") },
          { k: "write", ms: Math.max(0, total - first), c: "var(--accent)", t: L("Escribiendo la respuesta", "Writing the answer") }];
}

export function latencyBarHTML(layers) {
  const llm = layers && (layers.llm && layers.llm.ttft_ms != null ? layers.llm : layers.local_model && layers.local_model.ttft_ms != null ? { ...layers.local_model } : layers.llm);
  const seg = segments(llm);
  if (!seg) {
    const used = llm && (llm.status === "hit" || llm.status === "error");
    return `<div class="lt-bar lt-none">${used ? L("Latencia: sin dato (esta llamada no usó streaming)", "Latency: no data (this call did not stream)") : L("Latencia: esta petición no llamó a la IA", "Latency: this request did not call the AI")}</div>`;
  }
  const tot = seg.reduce((a, s) => a + s.ms, 0) || 1;
  const speed = llm.gen_ms ? `${tps(1000 * (llm.gen_out || 0) / llm.gen_ms)}` : "—";
  return `<div class="lt-bar"><div class="lt-track">${seg.filter((s) => s.ms > 0).map((s) => `<i style="flex:${s.ms};background:${s.c}" title="${esc(s.t)}: ${ms(s.ms)}"></i>`).join("")}</div>
    <div class="lt-leg">${seg.map((s) => `<span><b style="background:${s.c}"></b>${esc(s.t)} <strong>${ms(s.ms)}</strong></span>`).join("")}<span>${L("Velocidad", "Speed")} <strong>${speed}</strong></span>
    <span>${L("Total IA", "AI total")} <strong>${ms(Math.round(tot))}</strong></span></div></div>`;
}

export function latencyTableHTML(rows) {
  if (!rows || !rows.length) return `<p class="hint">${L("Aún no hay llamadas a la IA guardadas. Cuando Maestro use una, aquí verás su latencia por proveedor y versión.", "No saved AI calls yet. Once Maestro uses one, you'll see its latency per provider and version here.")}</p>`;
  return `<table class="mn-tbl mn-pg lt-tbl"><thead><tr><th>${L("Proveedor", "Provider")}</th><th>${L("Versión", "Version")}</th><th>${L("Llamadas", "Calls")}</th>
    <th title="${L("Tiempo hasta la primera señal de vida (razonamiento o texto)", "Time until the first sign of life (reasoning or text)")}">TTFT p50</th><th>TTFT p95</th>
    <th title="${L("Tiempo hasta el primer texto de la respuesta", "Time until the first answer text")}">${L("1.er texto p50", "1st text p50")}</th><th>${L("Velocidad p50", "Speed p50")}</th><th>${L("Velocidad p5 (la peor)", "Speed p5 (worst)")}</th><th>${L("Total p50", "Total p50")}</th><th>${L("Total p95", "Total p95")}</th></tr></thead><tbody>
    ${rows.map((r) => `<tr><td>${esc(r.provider)}</td><td>${esc(r.version)}</td><td>${r.requests}${r.no_data ? ` <small title="${L("Sin streaming: sin dato de TTFT", "No streaming: no TTFT data")}">(${r.no_data} ${L("sin dato", "no data")})</small>` : ""}</td>
    <td>${ms(r.ttft_p50)}</td><td>${ms(r.ttft_p95)}</td><td>${ms(r.first_text_p50)}</td><td>${tps(r.tok_s_p50)}</td><td>${tps(r.tok_s_p5)}</td><td>${ms(r.total_p50)}</td><td>${ms(r.total_p95)}</td></tr>`).join("")}</tbody></table>
    <p class="hint">${L("TTFT = primera señal de vida (razonamiento o texto). Maestro razona antes de escribir, por eso se mide también el primer texto. Llamadas sin streaming = «sin dato».", "TTFT = first sign of life (reasoning or text). Maestro reasons before writing, so the first text is measured too. Calls without streaming = “no data”.")}</p>`;
}

// 0.35.1 Goodput: % de peticiones con IA A TIEMPO (primera señal de vida dentro del objetivo de inicio Y respuesta completa dentro del de final).
// Cancelada, con error o sin respuesta = no a tiempo. Los objetivos se cambian en Ajustes → Límites.
export function goodputHTML(g) {
  if (!g || !g.requests) return `<div class="gp-card gp-empty"><b>${L("Goodput", "Goodput")}</b> · ${L("aún no hay peticiones con IA guardadas.", "no saved AI requests yet.")}</div>`;
  const day = g.daily || [];
  const bars = day.slice(-30).map((d) => `<i style="height:${Math.max(4, d.pct || 0)}%" class="${d.pct >= 90 ? "ok" : d.pct >= 70 ? "mid" : "bad"}" title="${esc(d.day)}: ${d.pct}% (${d.on_time}/${d.n})${d.cancelled ? ` · ${d.cancelled} ${L("canceladas", "cancelled")}` : ""}"></i>`).join("");
  const col = g.pct >= 90 ? "ok" : g.pct >= 70 ? "mid" : "bad";
  return `<div class="gp-card">
    <div class="gp-main"><span class="gp-pct ${col}">${g.pct}%</span><span class="gp-sub">${L("a tiempo", "on time")}<br><small>${g.on_time}/${g.requests} ${L("peticiones con IA", "AI requests")}</small></span></div>
    <div class="gp-mid"><div class="gp-slo"><b>${L("Objetivo de inicio", "Start target")}</b> ${ms(g.slo_start_ms)} · <b>${L("de final", "finish target")}</b> ${ms(g.slo_finish_ms)}
      ${g.provisional ? `<span class="gp-prov" title="${L(`Valores provisionales hasta tener ${g.provisional_days} días de datos (hay ${g.days_of_data}). Cámbialos en Ajustes → Límites.`, `Provisional values until ${g.provisional_days} days of data (you have ${g.days_of_data}). Change them in Settings → Limits.`)}">${L("provisional", "provisional")}</span>` : ""}</div>
      ${(g.providers || []).map((p) => `<div class="gp-row"><span>${esc(p.provider)}</span><div class="gp-track"><i class="${p.pct >= 90 ? "ok" : p.pct >= 70 ? "mid" : "bad"}" style="width:${p.pct || 0}%"></i></div><strong>${p.pct}%</strong><small>${p.on_time}/${p.n}${p.cancelled ? ` · ${p.cancelled} ${L("canc.", "canc.")}` : ""}</small></div>`).join("")}</div>
    <div class="gp-days" title="${L("Goodput por día (últimos 30 días)", "Goodput per day (last 30 days)")}">${bars}</div></div>
    <p class="hint">${L("A tiempo = primera señal de vida dentro del objetivo de inicio Y respuesta completa dentro del de final. Cancelada o con error = no a tiempo. Sin streaming no hay inicio medido: solo se exige el final.", "On time = first sign of life within the start target AND the whole answer within the finish target. Cancelled or errored = not on time. Without streaming there is no measured start: only the finish is required.")}</p>`;
}
