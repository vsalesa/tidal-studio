// Capturas de 0.33: el Monitor separa el modelo local (gratis) del LLM de pago.
//   OUT=../screenshots LANGS=en node v033b.js
const { chromium, open, shot, sunday, T } = require('./lib');
const LAYERS = [{ id: 'rules', es: 'Reglas locales', en: 'Local rules' }, { id: 'index', es: 'Índice de canciones (SQLite)', en: 'Song index (SQLite)' },
  { id: 'library', es: 'Tu biblioteca', en: 'Your library' }, { id: 'skills', es: 'Skills', en: 'Skills' }, { id: 'local_model', es: 'Modelo local (gratis)', en: 'Local model (free)' },
  { id: 'llm', es: 'LLM', en: 'LLM' }, { id: 'validate', es: 'Validación (candados)', en: 'Validation (locks)' }];
const idle = { status: 'skip' };
function monitor(lang) {
  const E = (es, en) => T(lang, es, en);
  const r = { id: 'a', text: E('sube el tempo a 120', 'set the tempo to 120'), t: Date.now() / 1000 - 30, done: true, answered_by: 'rules', total_ms: 480,
    steps: [{ kind: 'parser', matched: false }, { kind: 'gateway', accepted: true, ms: 410, tokens_in: 310, tokens_out: 24, contract: { intents: [{ type: 'set_tempo' }] } }],
    layers: { rules: { status: 'hit', ms: 480, hits: 1, rule: 'set_tempo', source: 'local-model', conf: 0.95, reply: E('Tempo a 120 BPM.', 'Tempo set to 120 BPM.'), note: 'local' }, index: idle, library: idle, skills: idle,
      local_model: { status: 'hit', ms: 410, tokens_in: 310, tokens_out: 24, calls: 1 }, llm: idle, validate: idle } };
  return { layers: LAYERS, requests: [r], summary: { requests: 1, without_llm: 1, share_without_llm: 1, tokens: 0, savings: { share: 0.74, sent: 900, avoided: 2580, free_local_model: 334, avoided_skills: 1200, avoided_local: 1046, local_requests: 2, avg_llm_tokens: 523, avg_is_measured: true } },
    router: { local_answers: true, layers: { index: true, library: true, skills: true, loops: true }, max_tokens: 0, max_candidates: 4 } };
}
(async () => {
  const lang = process.env.LANGS || 'en';
  const b = await chromium.launch();
  const o = await open(b, { lang, state: sunday(lang), routes: { '/api/monitor': () => monitor(lang), '/api/ledger': () => ({ baseline: [], recent: [] }) } });
  await o.page.click('#btn-monitor'); await o.page.waitForSelector('#monitor[open]'); await o.page.waitForTimeout(1800);
  await o.page.click('.mn-req >> nth=0'); await o.page.waitForTimeout(400);
  await o.page.click('[data-layer="local_model"]'); await o.page.waitForTimeout(400);
  await shot(o.page, T(lang, 'monitor-modelo-local', 'monitor-local-model'), lang);
  await b.close();
})();
