// Capturas de 0.35: Monitor en pestañas (sin scroll) y latencia de Maestro (TTFT, velocidad, p50/p95).
//   OUT=../screenshots LANGS=en node v035lat.js     (SIZE=1366x768 para comprobar que no hay scroll)
const { chromium, open, shot, sunday, T } = require('./lib');
const LAYERS = [
  { id: 'rules', es: 'Reglas locales', en: 'Local rules' }, { id: 'index', es: 'Índice de canciones (SQLite)', en: 'Song index (SQLite)' },
  { id: 'library', es: 'Tu biblioteca', en: 'Your library' }, { id: 'skills', es: 'Skills', en: 'Skills' },
  { id: 'llm', es: 'LLM', en: 'LLM' }, { id: 'validate', es: 'Validación (candados)', en: 'Validation (locks)' }];
const llm = (id, text, ago, ttft, ftext, ms, out) => ({ id, text, t: Date.now() / 1000 - ago, done: true, answered_by: 'llm', total_ms: ms + 40, steps: [],
  layers: { rules: { status: 'pass', ms: 1 }, index: { status: 'pass', ms: 3, hits: 1 }, library: { status: 'pass', ms: 4, hits: 30 }, skills: { status: 'pass', ms: 11, hits: 1 },
    llm: { status: 'hit', ms, calls: 1, tokens_in: 2900, tokens_out: out, cached: 2000, note: 'Claude', ttft_ms: ttft, first_text_ms: ftext, gen_ms: ms - ttft, gen_out: out }, validate: { status: 'pass' } } });
function monitor(lang) {
  const E = (es, en) => T(lang, es, en);
  const reqs = [llm('a', E('un bajo funky más saltarín', 'a funkier, bouncier bass'), 120, 900, 6200, 11800, 640), llm('b', E('añade un puente con acordes más abiertos', 'add a bridge with more open chords'), 60, 1100, 7400, 13200, 720),
    llm('c', E('baja el volumen del hi-hat', 'lower the hi-hat volume'), 30, 800, 2100, 4600, 210)];
  return { layers: LAYERS, requests: reqs, summary: { requests: 3, without_llm: 0, tokens: 1570 }, router: { local_answers: true, layers: { index: true, library: true, skills: true, loops: true }, max_tokens: 0, max_candidates: 4, index_hits: 3, confidence: 0.8 }, ai_timeout: 300, skills_mode: 'smart', index: { songs: 9, fts: true } };
}
const latency0 = [
  { provider: 'Claude', version: '0.35.0', requests: 18, no_data: 0, ttft_p50: 1000, ttft_p95: 2300, first_text_p50: 6800, first_text_p95: 12100, tok_s_p50: 62, tok_s_p5: 38, total_p50: 12200, total_p95: 21400 },
  { provider: 'Claude', version: '0.34.11', requests: 24, no_data: 24, ttft_p50: null, ttft_p95: null, first_text_p50: null, first_text_p95: null, tok_s_p50: null, tok_s_p5: null, total_p50: 13800, total_p95: 25100 },
  { provider: 'local', version: '0.35.0', requests: 41, no_data: 0, ttft_p50: 90, ttft_p95: 240, first_text_p50: null, first_text_p95: null, tok_s_p50: 118, tok_s_p5: 71, total_p50: 380, total_p95: 910 }];
const latency = [...latency0, ...[1,2,3,4,5,6].map((k) => ({ ...latency0[0], version: '0.34.' + k, provider: 'OpenAI' }))];
const goodput = { slo_start_ms: 5000, slo_finish_ms: 30000, requests: 83, on_time: 74, pct: 89.2, days_of_data: 9, provisional: true, provisional_days: 14,
  providers: [{ provider: 'Claude', n: 42, on_time: 35, cancelled: 3, no_ttft: 0, pct: 83.3 }, { provider: 'local', n: 41, on_time: 39, cancelled: 0, no_ttft: 0, pct: 95.1 }],
  daily: [92, 88, 95, 80, 85, 90, 78, 91, 96].map((p, i) => ({ day: '2026-11-' + (20 + i), n: 9, on_time: Math.round(9 * p / 100), cancelled: 0, no_ttft: 0, pct: p })) };
const recent = Array.from({ length: 30 }, (_, k) => k + 1).map((i) => ({ id: 'h' + i, t: Date.now() / 1000 - i * 90, text: ['un bajo funky', 'quita el hi-hat', 'sube el tempo', 'más reverb'][(i - 1) % 4], answered_by: i % 2 ? 'llm' : 'rules', total_ms: 9000 / i, tokens_in: 2900, tokens_out: 400, cached: 2000, version: '0.35.0', by_layer: {} }));
(async () => {
  const lang = (process.env.LANGS || 'en');
  const [w, h] = (process.env.SIZE || '1440x900').split('x').map(Number);
  const b = await chromium.launch();
  const { page } = await open(b, { lang, state: sunday(lang), viewport: { width: w, height: h },
    routes: { '/api/monitor': () => monitor(lang), '/api/ledger': () => ({ baseline: [{ version: '0.35.0', requests: 59, without_llm: 41, share_without_llm: 0.69, tokens_per_llm_request: 3300, tokens_cached: 36000, ms_p50: 380, ms_p95: 21400, local_ms_p95: 12 }], recent, latency, goodput, savings: { days: [], total: {} } }) } });
  await page.click('#btn-monitor'); await page.waitForSelector('#monitor[open]'); await page.waitForTimeout(1800);
  for (const [tab, en, es] of [['layers', 'monitor-layers', 'monitor-capas'], ['latency', 'monitor-latency', 'monitor-latencia'], ['hist', 'monitor-history', 'monitor-historico'], ['trace', 'monitor-trace-tab', 'monitor-rastro'], ['limits', 'monitor-limits', 'monitor-limites']]) {
    await page.click(`[data-mtab="${tab}"]`); await page.waitForTimeout(300);
    const over = await page.evaluate(() => { const d = document.querySelector('#monitor'), bd = document.querySelector('#monitor-body'); return { dlg: d.scrollHeight - d.clientHeight, body: bd.scrollHeight - bd.clientHeight, win: document.documentElement.scrollHeight - innerHeight }; });
    console.log(tab, JSON.stringify(over));
    if (!process.env.SIZE) await shot(page, T(lang, es, en), lang); else if (process.env.SHOT) await page.screenshot({ path: process.env.SHOT + '-' + tab + '.png' });
  }
  await b.close();
})();
