// Captura: «Dónde se guarda y cómo se llama» (renombrar aquí y en GitHub, repo/rama/carpeta, carpeta local).
//   OUT=../screenshots LANGS=en node locations.js
const { chromium, open, shot, sunday, T } = require('./lib');
(async () => {
  const lang = (process.env.LANGS || 'en');
  const b = await chromium.launch();
  const gh = { slug: 'untitled-2', ref: null, repo: 'you/songs', path: 'songs/untitled-2', remote: 'you/songs/songs/untitled-2', html_url: 'https://github.com/you/songs/tree/main/songs/untitled-2' };
  const { page } = await open(b, { lang, state: sunday(lang, { github: gh }), routes: {
    '/api/songs/local': () => ({ songs: [], folder: '/Users/you/Music/Tidal Studio/songs',
      status: { dir: '/Users/you/Music/Tidal Studio/songs', custom: true, default: '~/Library/Application Support/Tidal Studio/data/songs', songs: 12, writable: true } }),
  } });
  await page.click('#btn-file'); await page.click('[data-f=locations]');
  await page.waitForSelector('#locations[open] .loc-card');
  await page.waitForTimeout(600);
  await shot(page, T(lang, 'ubicacion-y-nombre', 'locations'), lang);
  await b.close();
})();
