// Capturas de 0.31: Ajustes → Repositorio privado de datos (comprobación de privacidad, áreas, restauración).
//   OUT=../screenshots LANGS=en node v031.js
const { chromium, open, shot, sunday, T } = require('./lib');
const now = Date.now() / 1000;
const st = {
  settings: { enabled: true, repo: 'you/tidal-studio-data', branch: 'main', memory: true, learning: true, executions: false, prompts: true, has_token: true },
  local: { memory: 24, learning: 31, executions: 412, prompts: 12 },
  check: { ok: true, repo: 'you/tidal-studio-data', exists: true, private: true, can_push: true, login: 'you', reason: '' },
  last_push: { ts: now - 300, counts: { memory: 6, learning: 31, prompts: 12 }, unchanged: false, commit_url: '' },
  last_restore: { applied: false, ts: now - 60, areas: { memory: { files: 6, plan: { pull: 24 } }, learning: { files: 2, rows: 31 }, executions: { files: 0, rows: 0 }, prompts: { files: 1, same: 12, different: 0 } } }, error: '' };
(async () => {
  const lang = process.env.LANGS || 'en';
  const b = await chromium.launch();
  const o = await open(b, { lang, state: sunday(lang), routes: { '/api/datarepo': () => st } });
  await o.page.click('#btn-settings'); await o.page.waitForSelector('#settings[open]');
  await o.page.evaluate(() => { const d = document.querySelector('#dr-section'); d.open = true; d.scrollIntoView(); });
  await o.page.waitForTimeout(900);
  await shot(o.page, T(lang, 'repo-datos-privado', 'private-data-repo'), lang);
  await b.close();
})();
