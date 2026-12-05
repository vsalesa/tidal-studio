// 0.35: Ajustes con pestañas + biblioteca unificada + skills en pestañas, sin scroll.
//   OUT=../screenshots LANGS=en node v035.js
const { chromium, open, shot, sunday, T } = require('./lib');
(async () => {
  const lang = (process.env.LANGS || 'en');
  const b = await chromium.launch();
  const { page } = await open(b, { lang, state: sunday(lang) });
  await page.click('#btn-settings'); await page.waitForTimeout(600);
  for (const [tab, en, es] of [['ai', 'settings-tabs', 'ajustes-pestanas'], ['sound', 'settings-tabs-sound', 'ajustes-pestanas-sonido'], ['limits', 'settings-tabs-limits', 'ajustes-pestanas-limites'], ['agents', 'agents-panel', 'red-agentes']]) {
    await page.click(`#set-tabs [data-tab=${tab}]`); await page.waitForTimeout(500);
    await shot(page, T(lang, es, en), lang);
  }
  await page.keyboard.press('Escape'); await page.waitForTimeout(300);
  await page.click('#btn-samples'); await page.waitForTimeout(1200);
  await shot(page, T(lang, 'biblioteca-pestanas', 'library-tabs'), lang);
  await page.keyboard.press('Escape'); await page.waitForTimeout(300);
  await page.click('#btn-skills'); await page.waitForTimeout(1000);
  await shot(page, T(lang, 'skills-pestanas', 'skills-tabs'), lang);
  await b.close();
})();
