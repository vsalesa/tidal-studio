// Capturas de 0.29: panel de Capacidades en Ajustes y el paso «Capacidad» del Monitor.
//   OUT=../screenshots LANGS=en node v029.js
const { chromium, open, shot, sunday, T } = require('./lib');
const LAYERS = [{ id: 'rules', es: 'Reglas locales', en: 'Local rules' }, { id: 'index', es: 'Índice de canciones (SQLite)', en: 'Song index (SQLite)' },
  { id: 'library', es: 'Tu biblioteca', en: 'Your library' }, { id: 'skills', es: 'Skills', en: 'Skills' }, { id: 'llm', es: 'LLM', en: 'LLM' }, { id: 'validate', es: 'Validación (candados)', en: 'Validation (locks)' }];
const idle = { status: 'skip' };
const caps = { complete: 11, hybrid: 3, defaults: 1, blocked: 1, llm_calls: 3, tokens_in: 410, tokens_out: 52, handled: 15, genres: 8, by_capability: { bass: 7, rhythm: 5, harmony: 4 } };
const step = { kind: 'capability', capability: 'bass', genre: 'funk', key: 'A minor', status: 'complete', resolved: ['instrument', 'rhythm', 'harmonic-anchors'], unresolved: [], filled: ['slot-1', 'slot-2'],
  slots: { 'slot-1': 3, 'slot-2': 7 }, llm: true, tokens_in: 140, tokens_out: 18, tokens_used: 158, tracks: ['d4'] };
function monitor(lang) {
  const E = (es, en) => T(lang, es, en);
  const r = { id: 'a', text: E('hazme un bajo de funk más interesante', 'make a funk bass, more interesting'), t: Date.now() / 1000 - 30, done: true, answered_by: 'rules', total_ms: 1400,
    steps: [{ kind: 'parser', matched: false, reason: 'no exact command' }, { kind: 'context', tracks: 3, bpm: 108 }, step],
    layers: { rules: { status: 'hit', ms: 1400, hits: 1, rule: 'capability-bass', source: 'capability', conf: 1, reply: E('He construido un bajo de funk…', 'I built a funk bass line…'), note: 'local' }, index: idle, library: idle, skills: idle, llm: idle, validate: idle } };
  return { layers: LAYERS, requests: [r], summary: { requests: 1, without_llm: 1, share_without_llm: 1, tokens: 158 }, router: { local_answers: true, layers: { index: true, library: true, skills: true, loops: true }, max_tokens: 0, max_candidates: 4, index_hits: 3, confidence: 0.8 }, ai_timeout: 300, skills_mode: 'smart', index: { songs: 9, fts: true } };
}
(async () => {
  const lang = process.env.LANGS || 'en';
  const b = await chromium.launch();
  let o = await open(b, { lang, state: sunday(lang), routes: { '/api/capabilities': () => caps } });
  await o.page.click('#btn-settings'); await o.page.waitForSelector('#settings[open]');
  await o.page.evaluate(() => { const d = document.querySelector('#cap-section'); d.open = true; d.scrollIntoView(); });
  await o.page.waitForTimeout(800);
  await shot(o.page, T(lang, 'capacidades', 'capabilities'), lang);
  o = await open(b, { lang, state: sunday(lang), routes: { '/api/monitor': () => monitor(lang), '/api/ledger': () => ({ baseline: [], recent: [] }) } });
  await o.page.click('#btn-monitor'); await o.page.waitForSelector('#monitor[open]'); await o.page.waitForTimeout(1800);
  await o.page.click('.mn-req >> nth=0'); await o.page.waitForTimeout(400);
  await o.page.click('[data-mtab="trace"]'); await o.page.waitForTimeout(300); await o.page.click('[data-step$=":capability"]'); await o.page.waitForTimeout(400);
  await shot(o.page, T(lang, 'monitor-capacidad', 'monitor-capability'), lang);
  await b.close();
})();
