import test from "node:test";
import assert from "node:assert/strict";
import { mdToHTML, esc } from "../../web/safe.js";

test("markdown basics", () => {
  assert.equal(mdToHTML("Hola **mundo** y *tú*"), "<p>Hola <strong>mundo</strong> y <em>tú</em></p>");
  assert.equal(mdToHTML("- a\n- b"), "<ul><li>a</li><li>b</li></ul>");
  assert.equal(mdToHTML("1. a\n2. b"), "<ol><li>a</li><li>b</li></ol>");
  assert.match(mdToHTML("usa `s \"bd\"`"), /<code>s &quot;bd&quot;<\/code>/);
  assert.match(mdToHTML("[web](https://a.b/c)"), /<a href="https:\/\/a.b\/c">web<\/a>/);
});
test("html and bad links are neutralised", () => {
  const h = mdToHTML('<img src=x onerror=alert(1)> [x](javascript:alert(1))');
  assert.ok(!h.includes("<img"));
  assert.ok(!h.includes("<a "));
  assert.equal(esc(`<>&"'`), "&lt;&gt;&amp;&quot;&#39;");
});
