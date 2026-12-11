// A2UI -> plantillas de hoy (web/a2ui-adapter.js): cada control guardado en los chats 0.37 se pinta IGUAL pasando por A2UI.
// Los mensajes A2UI los genera el servidor (tests/fixtures/components/a2ui_controls.json, snapshot de tests/test_components.py).
// Ejecuta: node --test tests/js
import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, writeFileSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
const dir = mkdtempSync(join(tmpdir(), "ts-a2ui-"));
cpSync(new URL("../../web/", import.meta.url), dir, { recursive: true });
writeFileSync(join(dir, "i18n.js"), "export const L = (es, en) => es; export const lang = () => 'es';");
writeFileSync(join(dir, "package.json"), '{"type":"module"}');
const { controlsHTML } = await import(join(dir, "controls.js"));
const A = await import(join(dir, "a2ui-adapter.js"));
const fx = (n) => JSON.parse(readFileSync(new URL(`../fixtures/components/${n}`, import.meta.url), "utf8"));
const CONTROLS = fx("controls_v0_37.json"), MESSAGES = fx("a2ui_controls.json"), SONG = fx("song_v0_37.json");
const state = { bpm: SONG.bpm, master: null, tracks: SONG.tracks.map((t) => ({ ...t, solo: false })) };

test("cada control 0.37 se pinta idéntico a través de A2UI", () => {
  const ctrls = A.a2uiToControls(MESSAGES);
  assert.equal(ctrls.length, CONTROLS.length, "un widget por control, mismo orden");
  CONTROLS.forEach((c, i) => {
    const direct = controlsHTML([c], state, 0), viaA2ui = controlsHTML([ctrls[i]], state, 0);
    assert.equal(viaA2ui, direct, `${c.tipo} ${c.pista || ""}`);
    assert.ok(direct.length > 80, `${c.tipo} produce HTML`);
  });
  assert.equal(controlsHTML(ctrls, state, 3), controlsHTML(CONTROLS, state, 3), "el panel entero");
});

test("las tarjetas siguen siendo UNA pieza pintada por card.js", () => {
  const html = controlsHTML(A.a2uiToControls(MESSAGES), state, 0);
  assert.equal((html.match(/class="ctl card"/g) || []).length, 2);   // tarjeta de pista + de canción
  assert.match(html, /data-t="song"/);
});

test("el valor sale del estado enlazado, no del componente", () => {
  const s = A.readSurface(MESSAGES);
  const sl = Object.values(s.comps).find((c) => c.component === "Slider" && c.value.path === "/pistas/d1/lpf");
  assert.deepEqual(sl.value, { path: "/pistas/d1/lpf" });
  assert.equal("valor" in sl, false);
  assert.equal(A.getPath(s.data, "/pistas/d1/lpf"), 800);
  assert.equal(A.getPath(s.data, "/bpm"), 100);
});

test("un componente desconocido se pinta como su texto de reserva", () => {
  const msgs = [{ version: "v0.9", updateComponents: { surfaceId: "s", components: [
    { id: "root", component: "Column", children: ["w0", "w1"] },
    { id: "w0", component: "HoloKnob", fallback: "Perilla holográfica: 0.5" },
    { id: "w1", component: "Text", text: "Control no disponible" }] } }];
  const ctrls = A.a2uiToControls(msgs);
  assert.deepEqual(ctrls.map((c) => c.tipo), ["__texto", "__texto"]);
  const html = controlsHTML(ctrls, state, 0);
  assert.match(html, /Perilla holográfica: 0\.5/);
  assert.match(html, /Control no disponible/);
});

test("un texto de reserva del servidor ocupa su hueco (los índices no se mueven)", () => {
  const msgs = JSON.parse(JSON.stringify(MESSAGES));
  const comps = msgs[1].updateComponents.components;
  comps[0].children.splice(1, 0, "wX");
  comps.push({ id: "wX", component: "Text", text: "Brillo: # lpf de d1" });
  const ctrls = A.a2uiToControls(msgs);
  assert.equal(ctrls[1].tipo, "__texto");
  assert.equal(ctrls[0].tipo, "deslizador");
  assert.equal(ctrls[2].tipo, "deslizador");
});

test("sin servidor se pinta directo (nunca desaparece)", async () => {
  const realFetch = globalThis.fetch;
  globalThis.fetch = async () => { throw new Error("offline"); };
  let ready = 0;
  A.configure({ onReady: () => { ready++; }, song: () => ({}), lang: () => "es" });
  A.forgetA2UI();
  const first = A.renderControls([CONTROLS[2]], state, 5);
  assert.match(first, /data-pending/);
  await A.prefetch([CONTROLS[2]]);
  assert.equal(A.renderControls([CONTROLS[2]], state, 5), controlsHTML([CONTROLS[2]], state, 5));
  globalThis.fetch = realFetch;
});
