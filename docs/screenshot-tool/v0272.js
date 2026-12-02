// Capturas de 0.27.2: órdenes exactas sin IA y el gráfico «quién respondió» del Monitor.
//   OUT=../screenshots LANGS=en node v0272.js
const { chromium, open, shot, sunday, T } = require('./lib');
const LAYERS = [
  { id: 'rules', es: 'Reglas locales', en: 'Local rules' }, { id: 'index', es: 'Índice de canciones (SQLite)', en: 'Song index (SQLite)' },
  { id: 'library', es: 'Tu biblioteca', en: 'Your library' }, { id: 'skills', es: 'Skills', en: 'Skills' },
  { id: 'llm', es: 'LLM', en: 'LLM' }, { id: 'validate', es: 'Validación (candados)', en: 'Validation (locks)' }];
const idle = { status: 'skip' };
const cmd = (id, text, rule, reply, ago) => ({ id, text, t: Date.now() / 1000 - ago, done: true, answered_by: 'rules', total_ms: 2, steps: [{ kind: 'parser', matched: true, rule, source: 'command', conf: 1, hits: 1 }],
  layers: { rules: { status: 'hit', ms: 1, hits: 1, rule, source: 'command', conf: 1, reply, note: 'local' }, index: idle, library: idle, skills: idle, llm: idle, validate: { status: 'skip' } } });
const llm = (id, text, ago) => ({ id, text, t: Date.now() / 1000 - ago, done: true, answered_by: 'llm', total_ms: 5200, steps: [],
  layers: { rules: { status: 'pass', ms: 1 }, index: { status: 'pass', ms: 3, hits: 1 }, library: { status: 'pass', ms: 4, hits: 30 }, skills: { status: 'pass', ms: 11, hits: 1 }, llm: { status: 'hit', ms: 5100, calls: 1, tokens_in: 2900, tokens_out: 380, cached: 2000 }, validate: { status: 'pass' } } });
function monitor(lang) {
  const E = (es, en) => T(lang, es, en);
  const reqs = [cmd('a', E('pon el tempo a 100', 'set tempo to 100'), 'set-tempo', E('Tempo a 100 BPM.', 'Tempo set to 100 BPM.'), 90), llm('b', E('un bajo funky más saltarín', 'a funkier, bouncier bass'), 80),
    cmd('c', E('quita la pista d3', 'remove track d3'), 'delete-track', E('Quito la pista d3 (Hi-hat). Puedes deshacerlo.', 'Removing track d3 (Hat). You can undo it.'), 60),
    cmd('d', E('pon el tempo a 124', 'set tempo to 124'), 'set-tempo', E('Tempo a 124 BPM.', 'Tempo set to 124 BPM.'), 40), llm('e', E('añade un puente con acordes más abiertos', 'add a bridge with more open chords'), 30)];
  return { layers: LAYERS, requests: reqs, summary: { requests: 5, without_llm: 3, share_without_llm: 0.6, tokens: 6560 }, router: { local_answers: true, layers: { index: true, library: true, skills: true, loops: true }, max_tokens: 0, max_candidates: 4, index_hits: 3, confidence: 0.8 }, ai_timeout: 300, skills_mode: 'smart', index: { songs: 9, fts: true } };
}
(async () => {
  const lang = (process.env.LANGS || 'en');
  const b = await chromium.launch();
  const { page } = await open(b, { lang, state: sunday(lang), routes: { '/api/monitor': () => monitor(lang), '/api/ledger': () => ({ baseline: [], recent: [] }) } });
  await page.click('#btn-monitor'); await page.waitForSelector('#monitor[open]'); await page.waitForTimeout(1800);
  await page.click('.mn-req >> nth=1'); await page.waitForTimeout(400);
  await shot(page, T(lang, 'monitor-ordenes-exactas', 'monitor-exact-commands'), lang);
  await b.close();
})();
