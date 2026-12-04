// Capturas de 0.34.3: panel de salida de audio (botón del encabezado y Ajustes).
//   OUT=../screenshots LANGS=en node v0343.js
const { chromium, open, shot, sunday, T } = require('./lib');
const audio = { out: 'MacBook Pro Speakers', rate: 48000, inputs: 0, devices: ['MacBook Pro Speakers', 'Digital Piano', 'AirPods Pro'], boot_devices: ['MacBook Pro Speakers'],
  problem: 'devices-changed', added: ['AirPods Pro'], removed: [], chosen: '', running: true, ready: true };
(async () => {
  const lang = (process.env.LANGS || 'en');
  const b = await chromium.launch();
  const { page } = await open(b, { lang, state: sunday(lang), routes: { '/api/audio': () => audio } });
  await page.click('#btn-audio'); await page.waitForSelector('.audio-panel[open]');
  await page.waitForTimeout(800);
  await shot(page, T(lang, 'audio-panel', 'audio-panel'), lang);
  await b.close();
})();
