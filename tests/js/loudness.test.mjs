// 0.38: igualar volumen de las opciones A/B, aviso «apenas se oirá», tarjeta de mezcla y compatibilidad con chats 0.37.
// Ejecuta: node --test tests/js
import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, writeFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
const dir = mkdtempSync(join(tmpdir(), "ts-loud-"));
cpSync(new URL("../../web/", import.meta.url), dir, { recursive: true });
writeFileSync(join(dir, "i18n.js"), "export const L = (es, en) => es; export const lang = () => 'es';");
writeFileSync(join(dir, "package.json"), '{"type":"module"}');
globalThis.document = { documentElement: { dataset: {} } };   // icons.js lee el tema
const Ld = await import(join(dir, "loudness.js"));
const { variantsHTML } = await import(join(dir, "variants.js"));
const { controlsHTML } = await import(join(dir, "controls.js"));
const A = await import(join(dir, "a2ui-adapter.js"));
const fx = (p) => JSON.parse(readFileSync(new URL(`../fixtures/${p}`, import.meta.url), "utf8"));

const state = { bpm: 120, master: null, tracks: [
  { id: "d1", name: "Kick", code: 's "bd*4" # gain 1.1', mix: { vol: 0, low: 0, mid: 0, high: 0 } },
  { id: "d4", name: "Bass", code: 'n "c2 c2 a1 f1" # s "supersaw" # gain 1', mix: { vol: -5.5, low: -4, mid: -3, high: 1 } },
] };
const opt = (codigo, extra = {}) => ({ titulo: "x", descripcion: "d", cambios: { pistas: [{ id: "d9", codigo }] }, ...extra });
const quiet = 's "hh*4" # gain 0.5', loud = 's "bd*4" # gain 1.2';

test("la estimación sube con el gain, con el peso del sonido y con la densidad", () => {
  assert.ok(Ld.trackLoudness('s "bd*4" # gain 1') > Ld.trackLoudness('s "bd*4" # gain 0.5'));
  assert.ok(Ld.trackLoudness('s "bd*4"') > Ld.trackLoudness('s "hh*4"'));
  assert.ok(Ld.trackLoudness('s "hh*16"') > Ld.trackLoudness('s "hh"'));
  assert.equal(Ld.eventCount('s "bd ~ sn [hh hh]"'), 4);
  assert.ok(Math.abs(Ld.trackLoudness('s "bd*4"', 3) - Ld.trackLoudness('s "bd*4"') - 3) < 1e-9, "mixDb se suma");
});

test("igualar volumen: las opciones quedan al mismo nivel (dentro del tope)", () => {
  const m = { variantes: [opt('s "bd*4" # gain 1'), opt('s "bd*4" # gain 0.5'), opt('s "bd*4" # gain 0.7')] };
  const g = Ld.optionGains(m, state, { match: true, solo: false });
  const levels = g.map((x) => x.level);
  assert.ok(Math.max(...levels) - Math.min(...levels) <= 0.5 + 1e-9, `niveles ${levels}`);
  assert.ok(g[1].match > 0 && g[0].match < 0, "la baja sube y la alta baja");
  assert.ok(g.every((x) => Math.abs(x.match) <= Ld.MATCH_MAX));
  // el volumen del usuario se suma encima y es independiente de la compensación
  m.variantes[0].volumen_db = 2;
  assert.equal(Ld.optionGains(m, state, { match: true })[0].user, 2);
});

test("sin igualar y sin volumen una opción suena exactamente como antes (0 dB)", () => {
  const m = { variantes: [opt('s "bd*4"'), opt('s "hh*8" # gain 0.3')] };
  for (const g of Ld.optionGains(m, state, { match: false, solo: false })) assert.equal(g.total, 0);
  assert.deepEqual(Ld.matchOffsets([-20]), [0]);          // una sola opción: nada que igualar
  assert.deepEqual(Ld.matchOffsets([-20, null]), [0, 0]); // opciones sin pistas (solo BPM): no se tocan
});

test("aviso de opción casi inaudible con sugerencia en dB", () => {
  const m = { variantes: [opt(loud), opt(quiet)] };
  const g = Ld.optionGains(m, state, { match: false });
  assert.equal(g[0].quiet, null);
  assert.ok(g[1].quiet && g[1].quiet.suggest >= 0.5, JSON.stringify(g[1].quiet));
  // aplicando la sugerencia, el aviso desaparece
  m.variantes[1].volumen_db = Math.min(Ld.VOL_LIM, g[1].quiet.suggest);
  assert.equal(Ld.optionGains(m, state, { match: false })[1].quiet, null);
});

test("las opciones 0.37 (sin volumen) se pintan y se cargan: mismo HTML sin volumen, y con él solo se añade la fila de volumen", () => {
  const chat = fx("v0_37/chat_all_controls.json").chat;
  const m = chat.find((x) => x.variantes && x.variantes.length);
  assert.ok(m, "el fixture 0.37 trae opciones");
  m.variantes.forEach((v) => assert.equal("volumen_db" in v, false));
  const plain = variantsHTML(m, 0, null, () => "");
  assert.doesNotMatch(plain, /va-vol|va-prefs/);          // sin `vol`, idéntico a 0.37
  const gains = Ld.optionGains(m, state, Ld.DEFAULT_PREFS);
  assert.equal(gains.length, m.variantes.length);
  gains.forEach((g) => assert.ok(Number.isFinite(g.total) && g.user === 0));
  const withVol = variantsHTML(m, 0, null, () => "", { prefs: Ld.DEFAULT_PREFS, gains });
  assert.equal(withVol.includes("va-vol"), m.picked == null);   // elegida/terminada: sin controles de volumen
});

test("Igualar volumen solo se activa en mensajes nuevos: un chat 0.37 suena como antes", () => {
  const old = fx("v0_37/chat_all_controls.json").chat.find((x) => x.variantes && x.variantes.length);
  assert.equal(Ld.prefsFor(old).match, false);
  assert.ok(Ld.optionGains(old, state, Ld.prefsFor(old)).every((g) => g.total === 0), "0 dB en todas: mismo sonido que en 0.37");
  assert.equal(Ld.prefsFor({ ...old, vaMatch: true }).match, true);       // mensaje nuevo
  assert.equal(Ld.prefsFor({ ...old, vaMatch: false }).match, false);     // el alumno lo apagó
  assert.equal(Ld.prefsFor({ ...old, v: 1 }).match, false, "migrado (v:1) pero antiguo: sigue apagado");
});

test("las opciones nuevas llevan Escuchar, volumen −/+, Elegir y los interruptores", () => {
  const m = { variantes: [opt(loud), opt(quiet)] };
  const h = variantsHTML(m, 2, null, () => "", { prefs: { match: true, solo: false }, gains: Ld.optionGains(m, state, { match: true }) });
  assert.match(h, /data-va="match"[^>]*checked/);
  assert.equal((h.match(/data-va="vol-"/g) || []).length, 2);
  assert.equal((h.match(/data-va="vol\+"/g) || []).length, 2);
  assert.equal((h.match(/data-va="pick"/g) || []).length, 2);
  assert.match(h, /data-va="solo-on"/);
});

test("la tarjeta de mezcla lee los valores de la canción, también vía A2UI, y la del master", () => {
  const s = { ...state, chat: [] };
  const direct = controlsHTML([{ tipo: "tarjeta_mezcla", pista: "d4" }], s, 0);
  assert.match(direct, /data-mixcard="1"/);
  assert.match(direct, /data-mx="vol"[^>]*value="-5.5"/);
  assert.match(direct, /data-mx="low"[^>]*value="-4"/);
  assert.match(direct, /data-mc="cut-on"/);
  assert.match(direct, /data-mc="solo"/);
  const ctrls = A.a2uiToControls([{ createSurface: { catalogId: "x" } }, { updateComponents: { components: [
    { id: "root", component: "Column", children: ["w0"] }, { id: "w0", component: "MixCard", track: "d4", fallback: "f", mix: { path: "/pistas/d4/mix" } }] } }]);
  assert.equal(controlsHTML(ctrls, s, 0), direct);
  const master = controlsHTML([{ tipo: "tarjeta_mezcla", pista: "master" }], s, 0);
  assert.match(master, /data-id="master"/);
  assert.doesNotMatch(master, /data-mc="solo"/);
  assert.match(controlsHTML([{ tipo: "tarjeta_mezcla", pista: "d77" }], s, 0), /ya no existe/);
});

test("espectro y curva estimados responden a la ecualización", () => {
  const flat = Ld.spectrumEstimate('s "bd*4"', {});
  const cut = Ld.spectrumEstimate('s "bd*4"', { low: -6 });
  assert.ok(cut[0] < flat[0] - 3 && Math.abs(cut[23] - flat[23]) < 1);
  assert.ok(Ld.eqResponse({ low: -4 }, 60) < -2 && Math.abs(Ld.eqResponse({ low: -4 }, 8000)) < 0.5);
});

test("opciones y sugerencias pasan por A2UI y se pintan igual", () => {
  const vs = [{ ...opt(loud), titulo: "Uno", descripcion: "a" }, { ...opt(quiet), titulo: "Dos <b>", descripcion: "" }];
  const m = { variantes: vs };
  const direct = variantsHTML(m, 0, null, () => "");
  const surface = (items, k) => [{ createSurface: {} }, { updateComponents: { components: [{ id: "root", component: "Column", children: items.map((_, i) => `o${i}`) },
    ...items.flatMap((it, i) => [{ id: `o${i}`, component: "Card", child: `o${i}c` }, { id: `o${i}c`, component: "Column", children: k.map((f, j) => `o${i}${j}`) },
      ...k.map((f, j) => ({ id: `o${i}${j}`, component: "Text", text: it[f] }))])] } }];
  const ui = A.a2uiToVariants(surface(vs, ["titulo", "descripcion"]));
  assert.deepEqual(ui, vs.map((v) => ({ titulo: v.titulo, descripcion: v.descripcion })));
  assert.equal(variantsHTML({ variantes: vs.map((v, k) => ({ ...v, ...ui[k] })) }, 0, null, () => ""), direct);
  assert.deepEqual(A.a2uiToIdeas(surface([{ titulo: "T", porque: "P", concepto: "C" }], ["titulo", "porque", "concepto"])), [{ titulo: "T", porque: "P", concepto: "C" }]);
  assert.deepEqual(A.ideaTexts([]), []);   // sin servidor ni caché se devuelve tal cual
});
