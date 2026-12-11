// Deshacer agrupado por tarjeta (web/history.js): los toques seguidos sobre UNA tarjeta de Maestro son UN paso. Ejecuta: node --test tests/js
import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, writeFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
const mem = new Map();
globalThis.localStorage = { getItem: (k) => (mem.has(k) ? mem.get(k) : null), setItem: (k, v) => mem.set(k, String(v)), removeItem: (k) => mem.delete(k) };
const dir = mkdtempSync(join(tmpdir(), "ts-hist-"));
cpSync(new URL("../../web/", import.meta.url), dir, { recursive: true });
writeFileSync(join(dir, "i18n.js"), "export const L = (es, en) => en; export const lang = () => 'en';");
writeFileSync(join(dir, "package.json"), '{"type":"module"}');
const H = await import(join(dir, "history.js"));

let now = 1000;
H.setClock(() => now);
const state = { projectId: "p1", bpm: 120, name: "x", tracks: [{ id: "d1", name: "Bass", kind: "bajo", code: "s \"bd\" # gain 1" }, { id: "d2", name: "Hat", kind: "percusion", code: "s \"hh\"" }] };
H.initHistory(state);
// un toque = save() -> record(): el temporizador de 700 ms se simula con flushPending
const touch = (mutate, group) => { mutate(); if (group) H.groupNext(group); H.record(state); H.flushPending(state); };
const n = () => H.entries().length;

test("varios toques rápidos en la misma tarjeta = UN paso de historial", () => {
  const n0 = n();
  touch(() => { state.tracks[0].code = "s \"bd\" # gain 0.9"; }, "card:2");
  now += 1000;
  touch(() => { state.tracks[1].code = "s \"hh*8\""; }, "card:2");          // otra pieza de la misma tarjeta
  now += 1500;
  touch(() => { state.bpm = 126; }, "card:2");                              // y el tempo
  assert.equal(n(), n0 + 1, "una sola entrada nueva");
  const last = H.entries().at(-1);
  assert.match(last.label, /BPM|code/i);
  const snap = H.undo(state);                                               // UN deshacer vuelve a antes de tocar la tarjeta
  assert.equal(snap.bpm, 120);
  assert.equal(snap.tracks[0].code, "s \"bd\" # gain 1");
  assert.equal(snap.tracks[1].code, "s \"hh\"");
});

test("otra tarjeta, un cambio normal o una pausa larga cortan el grupo", () => {
  Object.assign(state, { bpm: 120 }); state.tracks[0].code = "s \"bd\" # gain 1"; state.tracks[1].code = "s \"hh\"";
  H.resetHistory(state);
  const n0 = n();
  touch(() => { state.bpm = 100; }, "card:5");
  touch(() => { state.bpm = 101; }, "card:6");                              // otra tarjeta
  assert.equal(n(), n0 + 2);
  touch(() => { state.bpm = 102; });                                        // cambio sin tarjeta
  assert.equal(n(), n0 + 3);
  touch(() => { state.bpm = 103; }, "card:6");
  now += 10000;                                                             // pausa larga
  touch(() => { state.bpm = 104; }, "card:6");
  assert.equal(n(), n0 + 5);
});

test("tras deshacer, un cambio de tarjeta no reescribe el futuro", () => {
  H.resetHistory(state);
  touch(() => { state.bpm = 90; }, "card:9");
  H.undo(state);
  const len = n();
  touch(() => { state.bpm = 91; }, "card:9");
  assert.equal(n(), len, "la rama de rehacer se corta (push) y queda una entrada nueva en su lugar");
  assert.equal(H.entries().at(-1).current, true);
});
