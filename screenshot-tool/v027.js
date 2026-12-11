// Capturas de 0.27: rastro de recuperación en el Monitor RAG (memorias, skills con puntuación, cachés, LLM).
//   OUT=../screenshots LANGS=en node v027.js
const { chromium, open, shot, sunday, T } = require('./lib');

const LAYERS = [
  { id: 'rules', es: 'Reglas locales', en: 'Local rules' }, { id: 'index', es: 'Índice de canciones (SQLite)', en: 'Song index (SQLite)' },
  { id: 'library', es: 'Tu biblioteca', en: 'Your library' }, { id: 'skills', es: 'Skills', en: 'Skills' },
  { id: 'llm', es: 'LLM', en: 'LLM' }, { id: 'validate', es: 'Validación (candados)', en: 'Validation (locks)' }];
const L = (lang, es, en) => (lang === 'es' ? es : en);

function monitor(lang) {
  const now = Date.now() / 1000;
  const lay = (o) => Object.assign({ status: 'skip' }, o);
  const req = {
    id: 'r1', trace: '', text: L(lang, 'el bajo pisa al bombo, haz que respire', 'the bass clashes with the kick, make it breathe'), t: now - 20, done: true, answered_by: 'llm', total_ms: 6400,
    layers: { rules: lay({ status: 'pass', ms: 1, reason: 'no local rule matched' }), index: lay({ status: 'pass', ms: 3, hits: 2 }), library: lay({ status: 'pass', ms: 4, hits: 30 }),
      skills: lay({ status: 'pass', ms: 12, hits: 1, sections: 3, tokens_est: 1420 }), llm: lay({ status: 'hit', ms: 6300, calls: 1, tokens_in: 3120, tokens_out: 410, cached: 2100, note: 'claude' }), validate: lay({ status: 'pass', ms: 0, hits: 0 }) },
    steps: [
      { kind: 'parser', matched: false, reason: 'no local rule matched' },
      { kind: 'context', tracks: 5, bpm: 124, style: 'house', song: 'Sunday house' },
      { kind: 'memories', budget_tokens: 450, candidates: 14, sent: [
        { id: 12, scope: 'genre', why: 'match', score: 3.41, text: L(lang, 'Nunca uses reverb largo en el bombo', 'Never use a long reverb on the kick') },
        { id: 4, scope: 'global', why: 'match', score: 1.07, text: L(lang, 'Prefiero graves limpios y poco sincopados', 'I prefer clean, lightly syncopated lows') }] },
      { kind: 'cases', sent: [{ id: 3, title: L(lang, 'El bajo pisa el bombo en el estribillo', 'Bass clashes with the kick in the chorus'), score: 5.2 }] },
      { kind: 'skills', top_score: 24.1, floor: 10, below_floor: false, tokens_est: 1420, candidates: 280, groups: 4, domain: true, roles: ['bass'], genres: ['house'], tasks: [], budget_tokens: 2000,
        terms: ['bajo', 'bass', 'bassline', 'pisa', 'bombo', 'kick', 'respire', 'breathe'],
        dropped: [{ id: 1075, skill: 'music-composition', file: 'references/genres/hip-hop-rnb.md', heading: 'Hip-Hop and R&B › Quick decision matrix', score: 5.9, reason: 'below the cutoff 5.93 (25% of this skill best 23.71, 20% of overall best, min 0.5)' }, { id: 2662, skill: 'strudel', file: 'references/recipes.md', heading: 'Production Recipes › Bass Lines › Walking bass line', score: 4.19, reason: 'below the cutoff 5.89 (25% of this skill best 23.54, 20% of overall best, min 0.5)' }],
        sent: [
        { id: 845, skill: 'music-composition', file: 'references/instrument-idiom/bass.md', heading: 'Bass › Kick interaction', lines: [88, 121], score: 24.1, tokens: 610, reason: 'genre-scope', parents: [844], explain: { message: 17.4, context: 1.2, mult: [['role bass', 1.15], ['genre match', 1.25]] }, snippet: 'the bass should breathe around the kick: avoid sustaining on the downbeat unless the groove is a locked four-on-the-floor; shorten notes so the kick transient lands clean' },
        { id: 2210, skill: 'music-composition', file: 'references/form/arrangement-for-mix.md', heading: 'Low-end space', lines: [14, 40], score: 17.8, tokens: 480, reason: 'match', explain: { message: 15.4, context: 0, mult: [['role bass', 1.15]] }, snippet: 'carve low-end space: one instrument owns 40-100 Hz at a time' }] },
      { kind: 'cache', name: 'web lookups', hits: 0, misses: 0 },
      { kind: 'llm', calls: 1, tokens_in: 3120, tokens_out: 410, prompt_cache_reused: 2100, prompt_cache_new: 1020 }],
  };
  return { layers: LAYERS, requests: [req], summary: { requests: 14, without_llm: 5, share_without_llm: 0.357, tokens: 41200, skills_chars: 9000, skills_whole: 26000, skills_saved: 0.65, skills_tokens_est: 5200 },
    router: { local_answers: true, layers: { index: true, library: true, skills: true, loops: true }, max_tokens: 0, max_candidates: 4, index_hits: 3, confidence: 0.8 },
    ai_timeout: 300, skills_mode: 'smart', index: { songs: 9, fts: true }, knowledge: { available: true, sections: 2715, generation: 3 } };
}

const scenes = {
  async 'monitor-trace'(b, lang) {
    const { page } = await open(b, { lang, state: sunday(lang), routes: {
      '/api/monitor': () => monitor(lang),
      '/api/ledger': () => ({ baseline: [{ version: '0.26.3', requests: 40, without_llm: 11, share_without_llm: 0.275, llm_calls: 31, tokens_per_llm_request: 3400, tokens_cached: 52000, ms_p50: 5200, ms_p95: 9100, local_ms_p95: 38 },
        { version: '0.27.0', requests: 14, without_llm: 5, share_without_llm: 0.357, llm_calls: 9, tokens_per_llm_request: 2750, tokens_cached: 18000, ms_p50: 4300, ms_p95: 7800, local_ms_p95: 22 }], recent: [] }) } });
    await page.click('#btn-monitor'); await page.waitForSelector('#monitor[open]'); await page.waitForTimeout(1800);
    await page.click('[data-mtab="trace"]'); await page.waitForTimeout(300); await page.click('[data-step$=":sections"]'); await page.click('.mn-secrow'); await page.waitForTimeout(300);
    await page.evaluate(() => document.querySelector('.mn-steps')?.scrollIntoView({ block: 'start' }));
    await shot(page, T(lang, 'monitor-rastro', 'monitor-trace'), lang);
  },
};

(async () => {
  const langs = (process.env.LANGS || 'en').split(',');
  const b = await chromium.launch();
  const names = process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(scenes);
  for (const n of names) for (const l of langs) {
    try { await scenes[n](b, l); } catch (e) { console.error('FAIL', n, l, e.message.split('\n')[0]); }
  }
  await b.close();
})();
