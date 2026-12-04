// Encabezado sin botones repetidos: un solo altavoz/auriculares de audio; los libros abren la librería. Ejecuta: node --test tests/js
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const read = (f) => readFileSync(new URL(`../../web/${f}`, import.meta.url), "utf8");
const html = read("index.html"), app = read("app.js");
test("no hay un segundo botón de altavoz junto a la librería", () => {
  assert.ok(!html.includes('id="btn-instlib"'));
  assert.ok(!app.includes('#btn-instlib'));
  const header = html.slice(0, html.indexOf("</header>"));
  assert.equal((header.match(/data-icon="speaker"/g) || []).length, 2); // los dos pills de estado del motor... y el botón de audio
});
test("los libros abren la librería", () => {
  assert.match(app, /\$\("#btn-samples"\)\.onclick = \(\) => openLibrary/);
});
