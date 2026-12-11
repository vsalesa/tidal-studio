// Compatibilidad 0.38: historial con pasos desconocidos, migración de claves y texto del aviso. Ejecuta: node --test tests/js
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, writeFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
const dir = mkdtempSync(join(tmpdir(), "ts-compat-"));
const mod = (f) => readFileSync(new URL(`../../web/${f}`, import.meta.url), "utf8").replace(/import \{ L \} from "\.\/i18n\.js";/, "const L = (es, en) => en;");
const store = {};
globalThis.localStorage = { getItem: (k) => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); } };
writeFileSync(join(dir, "history.mjs"), mod("history.js"));
writeFileSync(join(dir, "migrate.mjs"), mod("migrate.js"));
const H = await import(join(dir, "history.mjs"));
const M = await import(join(dir, "migrate.mjs"));

const snap = (bpm) => JSON.stringify({ bpm, master: null, name: "", tracks: [{ id: "d1", name: "a", kind: "x", code: "s \"bd\"", muted: false, solo: false, mix: null }] });

test("un paso de kind desconocido no se puede deshacer y no revienta", () => {
  const state = { projectId: "p1", bpm: 100, tracks: [{ id: "d1", name: "a", kind: "x", code: 's "bd"' }] };
  store["tidal-studio-history-v1"] = JSON.stringify({ projectId: "p1", idx: 2, list: [
    { song: snap(90), label: "a", at: 1 }, { song: "{{no es json", label: "b", at: 2, kind: "song" }, { song: snap(100), label: "c", at: 3 }] });
  H.initHistory(state);
  const e = H.entries();
  assert.equal(e[1].undoable, true);          // kind song pero foto rota: se intenta y se avisa
  assert.equal(H.go(1), null);
  assert.match(H.takeNotice(), /another version/);
  assert.equal(H.takeNotice(), "");
  store["tidal-studio-history-v1"] = JSON.stringify({ projectId: "p1", idx: 1, list: [
    { song: snap(90), label: "a", at: 1 }, { song: snap(100), label: "futuro", at: 2, kind: "arrangement-edit" }] });
  H.restoreHistory(state, JSON.parse(store["tidal-studio-history-v1"]));
  assert.equal(H.entries()[1].undoable, false);
  assert.equal(H.go(1), null);
  assert.ok(H.takeNotice());
  assert.equal(H.go(0).bpm, 90);              // los pasos conocidos siguen valiendo
});

test("migrateKey conserva la clave vieja y no pisa la nueva", () => {
  store.old = '{"a":1}';
  assert.equal(M.migrateKey("old", "new", (s) => s + "!", localStorage), true);
  assert.equal(store.new, '{"a":1}!');
  assert.equal(store.old, '{"a":1}');
  assert.equal(M.migrateKey("old", "new", (s) => "otra", localStorage), false);
  assert.equal(store.new, '{"a":1}!');
  assert.equal(M.migrateKey("nada", "nuevo2", undefined, localStorage), false);
});

test("texto del aviso y versionOf", () => {
  assert.equal(M.versionOf({}), 0);
  assert.equal(M.versionOf({ v: 1 }), 1);
  assert.match(M.noticeText({ migrated: true, tracks: 3, messages: 5, toName: "0.38" }), /Song updated to 0\.38 format: 3 tracks, 5 chat messages\. Backup kept\./);
  assert.match(M.noticeText({ newer: true }), /newer version/);
  assert.equal(M.noticeText({ migrated: false }), null);
});
