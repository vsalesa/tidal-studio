// Temas: selector en Ajustes → Aspecto y la app con un tema angular, uno oscuro y uno de botones redondos.
//   OUT=../screenshots LANGS=en node themes.js
const { chromium, open, shot, sunday, T } = require('./lib');
(async () => {
  const lang = (process.env.LANGS || 'en');
  const b = await chromium.launch();
  const { page } = await open(b, { lang, state: sunday(lang) });
  await page.click('#btn-settings'); await page.waitForTimeout(600);
  await page.click('#set-tabs [data-tab=look]'); await page.waitForTimeout(900);
  await shot(page, T(lang, 'temas-selector', 'themes-picker'), lang);
  await page.keyboard.press('Escape'); await page.waitForTimeout(300);
  for (const [id, shape, es, en] of [['slate-atlas', 'angular', 'tema-angular', 'theme-angular'], ['crimson-night', '', 'tema-oscuro', 'theme-dark'], ['azure-day', '', 'tema-redondo', 'theme-round']]) {
    await page.evaluate(([id, shape]) => { localStorage.setItem('tidal-studio-theme', id); localStorage.setItem('tidal-studio-theme-shape', shape); }, [id, shape]);
    await page.reload(); await page.waitForTimeout(1500);
    await shot(page, T(lang, es, en), lang);
  }
  await b.close();
})();
