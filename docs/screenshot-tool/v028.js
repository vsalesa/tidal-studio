// Capturas de 0.28: panel del modelo local en Ajustes y la caja «Modelo local» del Monitor.
//   OUT=../screenshots LANGS=en node v028.js
const { chromium, open, shot, sunday, T } = require('./lib');
const lm = { enabled: true, state: 'ready', model_id: 'qwen2.5-1.5b-instruct-q4_k_m', model_mb: 986, binary: true, model_found: true, device: 'Metal', load_ms: 1840, last_ms: 410, tokens_per_s: 62, error: null, stats: { calls: 24, ok: 19, errors: 1, timeouts: 4 }, idle_unload_s: 600 };
(async () => {
  const lang = (process.env.LANGS || 'en');
  const b = await chromium.launch();
  const { page } = await open(b, { lang, state: sunday(lang), routes: { '/api/localmodel': () => lm } });
  await page.click('#btn-settings'); await page.waitForSelector('#settings[open]');
  await page.evaluate(() => { document.querySelector('#lmod-section').open = true; document.querySelector('#lmod-section').scrollIntoView(); });
  await page.waitForTimeout(800);
  await shot(page, T(lang, 'modelo-local', 'local-model'), lang);
  await b.close();
})();
