// Autotune UI (web/autotune-charts.js, web/autotune.js): gráficos, tarjetas y estados vacíos. Ejecuta: node --test tests/js
import { test } from "node:test";
import assert from "node:assert/strict";
globalThis.localStorage = { getItem: (k) => (k === "tidal-studio-lang" ? "en" : null), setItem() {} };
globalThis.document = { documentElement: {}, querySelector: () => null, querySelectorAll: () => [] };
Object.defineProperty(globalThis, "navigator", { value: { language: "en-US" }, configurable: true });
const C = await import("../../web/autotune-charts.js");
const A = await import("../../web/autotune.js");

const day = 86400, t0 = 1_800_000_000;
const series = Array.from({ length: 12 }, (_, i) => ({ ts: t0 + i * day, n: 30, goodput: 0.8 + i * 0.01, acceptance: 0.9, acceptance_lo: 0.85, acceptance_hi: 0.95, tokens_per_accepted: 600 - i * 10, total_p95: 12000, remote_share: 0.8 - i * 0.01, local_share: 0.2 }));
const health = { days: 30, provisional: false, series, phase_target: 25, requests: 360, slo: { start_ms: 5000, finish_ms: 30000 },
  tiles: { goodput: { value: 0.88, prev: 0.8 }, acceptance: { value: 0.9, prev: 0.91 }, tokens_per_accepted: { value: 434, prev: 612 }, local_share: { value: 0.31, prev: 0.2, target: 25 } },
  markers: [{ kind: "param_version", ts: t0 + 3 * day, n: 4, author: "R3", diff: { "router.max_tokens": [1800, 540] } }, { kind: "param_version", ts: t0 + 5 * day, n: 5, author: "undo", diff: {} },
    { kind: "app_version", ts: t0 + 6 * day, version: "0.38.4" }, { kind: "param_version", ts: t0 + 8 * day, n: 6, author: "user", diff: {} }] };

test("charts: 4 paneles, marcas por autor y objetivo de fase", () => {
  const { svg, model } = C.chartsSVG(health, { W: 800, panelH: 84 });
  assert.equal((svg.match(/class="atm-line"/g) || []).length, 4);
  assert.match(svg, /atm-ref/);                    // objetivo del SLO y de la fase (discontinuas)
  assert.match(svg, /atm-mk-auto/); assert.match(svg, /atm-mk-undo/); assert.match(svg, /atm-mk-user/); assert.match(svg, /atm-mk-app/);
  assert.equal((svg.match(/data-mark=/g) || []).length, 3);   // las marcas de la app no se pueden pulsar
  assert.equal(model.marks.length, 4);
  assert.match(svg, /atm-band/);
});
test("charts: el tercer gráfico alterna tokens y p95", () => {
  assert.match(C.chartsSVG(health, { mode: "tokens" }).svg, /Tokens per accepted answer/);
  assert.match(C.chartsSVG(health, { mode: "p95" }).svg, /Total time p95/);
});
test("charts: sin datos no hay SVG (estado vacío)", () => {
  assert.equal(C.chartsSVG({ series: [] }).svg, "");
  assert.equal(C.chartsSVG(null).model.empty, true);
  assert.ok(C.tilesHTML({ tiles: {}, days: 30 }).includes("—"));   // tarjetas sin medir: guion, nunca un 0 inventado
});
test("charts: semáforo y variación de las tarjetas", () => {
  const t = Object.fromEntries(C.tilesModel(health).map((x) => [x.id, x]));
  assert.equal(t.goodput.light, "ok"); assert.match(t.goodput.delta, /\+8 pts/);
  assert.equal(t.local.light, "ok"); assert.match(t.local.delta, /target 25%/);
  assert.equal(t.tokens.light, "ok");
  assert.equal(C.tilesModel({ ...health, tiles: { ...health.tiles, goodput: { value: 0.6, prev: 0.8 } } })[0].light, "bad");
});
test("charts: sparkline necesita dos puntos", () => {
  assert.equal(C.spark([1]), ""); assert.match(C.spark([1, 2, 3]), /polyline/);
});
test("charts: autor de la marca", () => {
  assert.equal(C.authorKind("R3"), "auto"); assert.equal(C.authorKind("user"), "user"); assert.equal(C.authorKind("reset"), "undo"); assert.equal(C.authorKind("migration"), "migr");
});

const card = { id: "a1", kind: "change", title_en: "Trim max tokens", title_es: "Recortar", key: "router.max_tokens", from: 1800, to: 540, risk: "low", state: "proposed",
  evidence: [{ metric: "gen_out_p95", value: 410, n: 40, window_days: 30 }], expected: "Fewer tokens.", explanation: "Stored why." };
test("tarjeta: propuesta ofrece Aprobar, Descartar, ¿Por qué? y No volver a preguntar", () => {
  const h = A.cardHTML(card);
  for (const a of ["approve", "dismiss", "why", "mute-open"]) assert.match(h, new RegExp(`data-at-act="${a}"`));
  assert.match(h, /1800/); assert.match(h, /Stored why\./);      // la explicación viene guardada: sin llamada al LLM
  assert.doesNotMatch(h, /data-at-act="undo"/);
});
test("tarjeta: aplicada muestra Deshacer y progreso, nunca Aprobar", () => {
  const h = A.cardHTML({ ...card, state: "observing", observe: { done: 18, total: 30 } });
  assert.match(h, /data-at-act="undo"/); assert.doesNotMatch(h, /data-at-act="approve"/); assert.match(h, /18 of 30/); assert.match(h, /width:60%/);
});
test("tarjeta: veredicto con sparkline, receta con backtest, resumen con tarjetas dentro", () => {
  assert.match(A.cardHTML({ ...card, kind: "verdict", state: "kept", verdict: "kept", sparkline: [0.8, 0.9, 0.92] }), /polyline/);
  const r = A.cardHTML({ ...card, kind: "recipe", key: "recipe:r1", from: null, to: { template: "sube el volumen de {x}" }, expected: "backtest 12/12" });
  assert.match(r, /backtest 12\/12/); assert.match(r, /sube el volumen/);
  const d = A.cardHTML({ id: "d1", kind: "digest", title_en: "2 proposals", title_es: "2 propuestas", items: [card, { ...card, id: "a2" }] });
  assert.equal((d.match(/data-at-card=/g) || []).length, 3);
});
test("tarjeta: el texto del servidor se escapa", () => {
  assert.doesNotMatch(A.cardHTML({ ...card, title_en: "<img src=x onerror=alert(1)>" }), /<img/);
});
test("etiqueta de respuesta: receta o caché; nada para otras", () => {
  assert.match(A.replyLabelHTML({ kind: "recipe", label_en: "learned recipe" }), /learned recipe/);
  assert.match(A.replyLabelHTML({ kind: "cache" }), /from cache/);
  assert.equal(A.replyLabelHTML({ kind: "run" }), ""); assert.equal(A.replyLabelHTML(null), "");
});

test("fmtVal: 0 en max_tokens se muestra como automático con el valor efectivo", () => {
  assert.equal(A.fmtVal(0, "router.max_tokens"), "auto (1800)");
  assert.equal(A.fmtVal(0, "agents.roles.acordes.max_tokens"), "auto");
  assert.equal(A.fmtVal(0, "limits.lm_conf"), "0");
  assert.equal(A.fmtVal(540, "router.max_tokens"), "540");
});

test("trText: en inglés no toca nada", () => {
  assert.equal(A.trText("Fewer cut-off answers."), "Fewer cut-off answers.");
});
