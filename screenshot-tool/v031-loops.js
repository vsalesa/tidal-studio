// Long-loops shots (loader, slices, variations, track). Needs python3 (mkloops.py makes two demo loops).
//   OUT=../screenshots LANGS=en,es node v031-loops.js
const { execFileSync } = require('child_process'); const fs = require('fs'); const os = require('os'); const path = require('path');
const { chromium, open, shot, sunday, T, BASE } = require('./lib');
const base = process.env.BASE || 'http://127.0.0.1:8765';
async function seed() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'lp-')); execFileSync('python3', [path.join(__dirname, 'mkloops.py'), dir]);
  for (const f of fs.readdirSync(dir)) await fetch(`${base}/api/loops/upload?filename=${encodeURIComponent(f)}`, { method: 'POST', body: fs.readFileSync(path.join(dir, f)) });
}
const scenes = {
  async loops(b, lang) {
    const { page } = await open(b, { lang, state: sunday(lang, { bpm: 95 }) });
    await page.click('#btn-samples'); await page.waitForTimeout(800); await page.click('[data-libnav="samples"]'); await page.waitForTimeout(800);
    await page.click('#sm-body .np-tabs [data-tab="loops"]'); await page.waitForTimeout(1500);
    await shot(page, T(lang, 'loops-cargador', 'loops-loader'), lang);
    await page.locator('[data-lp="toggle"]').first().click(); await page.waitForTimeout(900);
    await page.locator('[data-lp="mode"][data-m="slices"]').click(); await page.waitForTimeout(600);
    await shot(page, T(lang, 'loops-trozos', 'loops-slices'), lang);
    await page.locator('[data-lp="mode"][data-m="vary"]').click(); await page.waitForTimeout(600);
    await shot(page, T(lang, 'loops-variaciones', 'loops-variations'), lang);
    await page.locator('[data-lp="add"]').first().click(); await page.waitForTimeout(900);
    await page.keyboard.press('Escape'); await page.click('#sm-close, .modal .close, [data-a="close"]').catch(() => {}); await page.waitForTimeout(700);
    await page.locator('textarea', { hasText: 'dembow' }).first().scrollIntoViewIfNeeded().catch(() => {}); await page.waitForTimeout(400);
    await shot(page, T(lang, 'loops-pista', 'loops-track'), lang);
  },
};
(async () => {
  await seed();
  const langs = (process.env.LANGS || 'en').split(','); const b = await chromium.launch();
  for (const l of langs) { try { await scenes.loops(b, l); } catch (e) { console.error('FAIL loops', l, e.message.split('\n')[0]); } }
  await b.close();
})();
