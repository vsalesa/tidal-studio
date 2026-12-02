// Capturas de 0.30: el Learning Lab (embudo, candidatas con pruebas, duplicadas por fusionar).
//   OUT=../screenshots LANGS=en node v030.js
const { chromium, open, shot, sunday, T } = require('./lib');
const now = Date.now() / 1000;
const mem = (id, status, text, ev, extra = {}) => ({ id, uid: 'u' + id, scope: 'global', scope_key: '', text, text_en: '', subject: '', source: 'chat', evidence: ev, status, auto: 0, note: '', created: now - 9000, updated: now - 100 * id, ...extra });
(async () => {
  const lang = process.env.LANGS || 'en';
  const E = (es, en) => T(lang, es, en);
  const ms = [mem(1, 'approved', E('Prefiero el bajo grave y redondo', 'I prefer a deep, round bass'), 3, { source: 'manual' }),
    mem(2, 'pending', E('Quiero los hats suaves y cortos', 'I want soft, short hi-hats'), 4), mem(3, 'pending', E('Quiero los hats suaves, no tan largos', 'I want soft hi-hats, not so long'), 2),
    mem(4, 'pending', E('La caja con mucha reverb', 'Snare with lots of reverb'), 1, { note: E('contradice: #9 Nunca reverb en la caja', "contradicts: #9 Never reverb on the snare") }), mem(5, 'rejected', E('Todo muy fuerte', 'Everything very loud'), 1)];
  const evs = (a) => a.map(([k, x, d]) => ({ ts: now - d, kind: k, excerpt: x, song_id: 's1' }));
  const learning = { funnel: { observed: 17, candidates: 3, approved: 5, rejected: 2, merged: 1, auto_approved: 0 }, gate: { require_approval: true },
    candidates: [{ ...ms[1], evidence_rows: evs([['chat', E('hazlos más suaves', 'make them softer'), 3600], ['chat', E('los hats cortos y suaves', 'short, soft hi-hats'), 86400]]) },
      { ...ms[2], evidence_rows: evs([['chat', E('menos largos los hats', 'hats less long'), 7200]]) },
      { ...ms[3], evidence_rows: evs([['chat', E('pon mucha reverb a la caja', 'put lots of reverb on the snare'), 5000]]) }],
    duplicates: [{ keep: 2, drop: 3, score: 0.67, keep_text: ms[1].text, drop_text: ms[2].text }] };
  const memory = { settings: { auto_approve: false, observe_chat: true, learn_picks: true, backup: true }, memories: ms, stats: { approved: 5, pending: 3, rejected: 2, styles: 0, cases: 0, log: 9 }, sync: {}, cases: [], github: false, backup: {}, styles_list: [] };
  const b = await chromium.launch();
  const o = await open(b, { lang, state: sunday(lang), routes: { '/api/memory': () => memory, '/api/learning': () => learning, '/api/styles': () => ({ styles: [] }) } });
  await o.page.click('#btn-memory'); await o.page.waitForSelector('#memory[open]');
  await o.page.click('[data-tab="inbox"]'); await o.page.waitForTimeout(900);
  await shot(o.page, T(lang, 'learning-lab', 'learning-lab'), lang);
  await b.close();
})();
