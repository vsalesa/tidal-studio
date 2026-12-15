// Capturas de 0.38.4 (Autotune): Ajustes → Autotune, tarjetas en el chat y Monitor → Autotune (Salud, Versiones, Cronología, Tokens).
// Necesita un estudio con datos de demo: python3 tools/seed_autotune_demo.py <datos>  y  TIDAL_STUDIO_USERDATA=<datos> TIDAL_STUDIO_DATA=<datos> python3 server/app.py --port N
//   BASE=http://127.0.0.1:N OUT=/ruta LANGS=en node v0384.js
const { chromium, open, shot, sunday, T, BASE } = require('./lib');
(async () => {
  const lang = process.env.LANGS || 'en';
  const get = (p) => fetch(BASE + p).then((r) => r.json());
  const at = await get('/api/autotune');
  const cards = at.pending_cards || [];
  const ch = (at.inbox || []).filter((c) => c.kind !== 'recipe').slice(0, 1);
  const rec = (at.inbox || []).filter((c) => c.kind === 'recipe').slice(0, 1);
  const hist = await get('/api/autotune/history?page=1&per=20');
  const verdict = (hist.changes || []).find((c) => c.verdict === 'kept' && c.sparkline && c.sparkline.length);
  const obs = (at.observing || [])[0];
  const msgs = [
    { role: 'user', content: T(lang, 'Haz que los acordes suenen más suaves', 'Make the chords sound softer') },
    { role: 'assistant', content: T(lang, 'Hecho: bajé la velocidad de los acordos y añadí un filtro suave. ¿Quieres oírlo contra la versión anterior?', 'Done: I lowered the chord velocity and added a gentle low-pass. Want to hear it against the previous version?'),
      autotune: { kind: 'recipe', id: 'r1', label_en: 'learned recipe', label_es: 'receta aprendida' }, monitorId: 'demo' },
    ...(verdict ? [{ role: 'system', content: '', atcard: { ...verdict, kind: 'verdict' } }] : []),
    ...(obs ? [{ role: 'system', content: '', atcard: obs }] : []),
    ...(ch.length ? [{ role: 'system', content: '', atcard: ch[0] }] : []),
  ];
  const b = await chromium.launch();
  const vp = { width: 1366, height: 768 };
  const mk = async () => { const x = await open(b, { lang, state: sunday(lang, { chat: msgs, lang, ideas: [] }), viewport: vp, wait: 1500 }); await x.page.evaluate(() => { document.querySelectorAll('.upd-bar').forEach((e) => e.remove()); }); await x.page.addStyleTag({ content: '.upd-bar,.upd-banner{display:none!important}' }); return x; };
  let o = await mk();
  await o.page.click('#btn-settings'); await o.page.waitForSelector('#settings[open]');
  await o.page.click('#set-tabs [data-tab=autotune]'); await o.page.waitForTimeout(900);
  await shot(o.page, T(lang, 'autotune-ajustes', 'autotune-settings'), lang);
  await o.page.click('[data-at-view=inbox]'); await o.page.waitForTimeout(500);
  await shot(o.page, T(lang, 'autotune-bandeja', 'autotune-inbox'), lang);
  await o.page.click('[data-at-view=params]'); await o.page.waitForTimeout(500);
  await shot(o.page, T(lang, 'autotune-parametros', 'autotune-parameters'), lang);
  await o.ctx.close();
  o = await mk();
  await o.page.waitForTimeout(1500);
  await o.page.evaluate(() => { document.querySelectorAll('.upd-bar').forEach((e) => e.remove()); const h = document.querySelector('#btn-hide-ideas'); if (h && !document.querySelector('.panel.assistant.ideas-off')) h.click(); });
  await o.page.waitForTimeout(600);
  await shot(o.page, T(lang, 'autotune-chat', 'autotune-chat'), lang);
  await o.ctx.close();
  o = await mk();
  await o.page.click('#btn-monitor'); await o.page.waitForSelector('#monitor[open]');
  await o.page.click('[data-mtab=autotune]'); await o.page.waitForSelector('.atm-svg', { timeout: 8000 }); await o.page.waitForTimeout(600);
  const hit = o.page.locator('.atm-hit').nth(5);
  if (await hit.count()) { await hit.hover(); await o.page.waitForTimeout(900); }
  await o.page.screenshot({ path: `${process.env.OUT}/${lang === 'es' ? 'es/' : ''}${T(lang, 'autotune-salud', 'autotune-health')}.png` });   // sin mover el ratón: la burbuja de la marca sigue visible
  await o.page.mouse.move(5, 5);
  for (const [v, n] of [['versions', ['autotune-versiones', 'autotune-versions']], ['timeline', ['autotune-cronologia', 'autotune-timeline']], ['tokens', ['autotune-tokens', 'autotune-tokens']]]) {
    await o.page.click(`[data-atm-view=${v}]`); await o.page.waitForTimeout(900);
    await shot(o.page, T(lang, n[0], n[1]), lang);
  }
  await b.close();
})();
