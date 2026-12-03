// Timeline shots (timeline, timeline-event, timeline-code). OUT=../screenshots LANGS=en,es node v031-shots.js
const { chromium, open, shot, sunday, T } = require('./lib');
const scenes = {
  async timeline(b, lang) {
    const { page } = await open(b, { lang, state: sunday(lang) });
    await page.click('.tab[data-tab="timeline"]'); await page.waitForTimeout(1800);
    await shot(page, T(lang, 'linea-de-tiempo', 'timeline'), lang);
    await page.locator('.tl-ev').nth(3).hover(); await page.waitForTimeout(500);
    await shot(page, T(lang, 'linea-de-tiempo-nota', 'timeline-event'), lang);
    await page.mouse.move(1, 1);
    await page.locator('.tl-ref').first().hover(); await page.waitForTimeout(500);
    await shot(page, T(lang, 'linea-de-tiempo-codigo', 'timeline-code'), lang);
  },
};
(async () => {
  const langs = (process.env.LANGS || 'en').split(','); const b = await chromium.launch();
  const names = process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(scenes);
  for (const n of names) for (const l of langs) { try { await scenes[n](b, l); } catch (e) { console.error('FAIL', n, l, e.message.split('\n')[0]); } }
  await b.close();
})();
