// Capturas de 0.33: instalación del modelo local desde Ajustes (equipo detectado, recomendación, progreso).
//   OUT=../screenshots LANGS=en node v033.js
const { chromium, open, shot, sunday, T } = require('./lib');
const lm = { enabled: true, state: 'missing', model_id: 'qwen2.5-1.5b-instruct-q4_k_m', model_mb: null, binary: false, model_found: false, device: 'Metal', load_ms: null, last_ms: null, tokens_per_s: null, error: null, stats: { calls: 0, ok: 0, errors: 0, timeouts: 0 }, idle_unload_s: 600 };
const setup = { phase: 'model', part: 'model', done: 612 * 1048576, total: 1065 * 1048576, error: '', log: ['engine b12949 installed'], supported: true, engine_tag: 'b12949', model_mb: 1065, verdict: 'enable', why: 'metal',
  hardware: { os: 'macos', arch: 'arm64', cpu_threads: 10, ram_gb: 32, gpu: 'metal', gpu_name: 'Apple M5', vram_mb: 0 }, installed: { engine: true, model: false } };
(async () => {
  const lang = (process.env.LANGS || 'en');
  const b = await chromium.launch();
  const { page } = await open(b, { lang, state: sunday(lang), routes: { '/api/localmodel': () => lm, '/api/localmodel/setup': () => setup } });
  await page.click('#btn-settings'); await page.waitForSelector('#settings[open]');
  await page.evaluate(() => { document.querySelector('#lmod-section').open = true; document.querySelector('#lmod-section').scrollIntoView(); });
  await page.waitForTimeout(1200);
  await shot(page, T(lang, 'modelo-local-instalar', 'local-model-install'), lang);
  await b.close();
})();
