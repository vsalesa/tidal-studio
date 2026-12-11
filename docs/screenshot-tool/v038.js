// 0.38 checks (Playwright + the mock Maestro replies of scenes.js): dynamic mix card and A/B option volume.
// Needs a studio on BASE (see README). Usage: node v038.js   (exit code 1 if something fails)
const assert = require('assert');
const { chromium, open, sunday } = require('./lib');
const { chatMock, mixCardReply, hatOptionsReply } = require('./scenes');

const song = (page) => page.evaluate(() => JSON.parse(localStorage.getItem('tidal-studio-session-v2')));
const track = async (page, id) => (await song(page)).tracks.find((t) => t.id === id);
const send = async (page, txt) => { await page.fill('#chat-input', txt); await page.press('#chat-input', 'Enter'); };
const histLen = (page) => page.evaluate(() => JSON.parse(localStorage.getItem('tidal-studio-history-v1') || '{"list":[]}').list.length);

async function mixCard(b) {
  const st = sunday('en'); st.selected = 'd4';
  const { page } = await open(b, { lang: 'en', state: st, routes: { '/api/chat': chatMock('en', [[/./, mixCardReply('en')]]) } });
  const evals = []; page.on('request', (r) => { if (r.url().includes('/api/eval')) evals.push(r.postData() || ''); });
  await page.click('#btn-play'); await page.waitForTimeout(800);
  await send(page, 'the bass is too loud and muddy');
  await page.waitForSelector('.mixcard', { timeout: 8000 });
  const before = (await track(page, 'd4')).mix, h0 = await histLen(page);
  await page.waitForTimeout(900);
  // volume, EQ and low cut apply live and bind to the song's state (same values as Mix)
  await page.locator('.mixcard input[data-mx="vol"]').fill('-5.5');
  await page.locator('.mixcard input[data-mx="low"]').fill('-8');
  await page.locator('.mixcard input[data-mx="mid"]').fill('-1');
  await page.selectOption('.mixcard [data-mc="cut-hz"]', '50');   // choosing a frequency turns the cut on
  await page.waitForTimeout(1200);
  const t = await track(page, 'd4');
  assert.strictEqual(t.mix.vol, -5.5); assert.strictEqual(t.mix.low, -8); assert.strictEqual(t.mix.mid, -1);
  assert.match(t.code, /# hpf 50/, 'low cut writes # hpf');
  assert.ok(evals.some((c) => /# amp 0\.2/.test(c) && /# eqlow \(-8\)/.test(c)), 'live eval carries amp and eqlow');
  assert.strictEqual(await page.inputValue('.mixcard input[data-mx="vol"]'), '-5.5');
  assert.match(await page.textContent('.mixcard [data-was]'), /was/);
  assert.ok(!(await page.isDisabled('.mixcard [data-mc="undo"]')) && !(await page.isDisabled('.mixcard [data-mc="ab"]')), 'Undo and A/B enabled after changes');
  // the same value shows in the Mix tab
  await page.click('.tab[data-tab="mixer"]'); await page.waitForTimeout(300);
  assert.strictEqual(await page.inputValue('.mx-strip[data-id="d4"] input[data-mx="vol"]'), '-5.5');
  await page.click('.tab[data-tab="tracks"]').catch(() => {});
  // ONE undo step for everything done on the card
  await page.waitForTimeout(900);
  assert.strictEqual((await histLen(page)) - h0, 1, 'one history step for the whole card');
  // A/B against before, then back
  await page.click('.mixcard [data-mc="ab"]'); await page.waitForTimeout(400);
  assert.deepStrictEqual({ ...(await track(page, 'd4')).mix }, { vol: before.vol, low: before.low, mid: before.mid, high: before.high });
  await page.click('.mixcard [data-mc="ab"]'); await page.waitForTimeout(400);
  assert.strictEqual((await track(page, 'd4')).mix.vol, -5.5);
  await page.waitForTimeout(900);
  await page.click('#btn-undo'); await page.waitForTimeout(600);
  const u = await track(page, 'd4');
  assert.deepStrictEqual(u.mix, before, 'undo restores the mix'); assert.doesNotMatch(u.code, /hpf/);
  // Keep / card Undo
  await page.locator('.mixcard input[data-mx="vol"]').fill('-9'); await page.waitForTimeout(300);
  await page.click('.mixcard [data-mc="undo"]'); await page.waitForTimeout(400);
  assert.strictEqual((await track(page, 'd4')).mix.vol, before.vol, 'card Undo');
  await page.locator('.mixcard input[data-mx="vol"]').fill('-3'); await page.click('.mixcard [data-mc="keep"]'); await page.waitForTimeout(300);
  assert.ok(await page.isDisabled('.mixcard [data-mc="keep"]'));
  assert.strictEqual((await track(page, 'd4')).mix.vol, -3);
  console.log('ok mix card');
}

async function lowCutOnly(b) {
  const st = sunday('en'); st.selected = 'd4';
  const { page } = await open(b, { lang: 'en', state: st, routes: { '/api/chat': chatMock('en', [[/./, mixCardReply('en')]]) } });
  await send(page, 'the bass is muddy');
  await page.waitForSelector('.mixcard', { timeout: 8000 });
  assert.ok(await page.isDisabled('.mixcard [data-mc="undo"]'), 'untouched card: Undo disabled');
  await page.selectOption('.mixcard [data-mc="cut-hz"]', '80'); await page.waitForTimeout(500);
  assert.ok(!(await page.isDisabled('.mixcard [data-mc="undo"]')) && !(await page.isDisabled('.mixcard [data-mc="ab"]')), 'low cut alone enables Undo and A/B');
  await page.click('.mixcard [data-mc="undo"]'); await page.waitForTimeout(400);
  assert.doesNotMatch((await track(page, 'd4')).code, /hpf/);
  console.log('ok low cut');
}

async function optionVolume(b) {
  const { page } = await open(b, { lang: 'en', state: sunday('en'), routes: { '/api/chat': chatMock('en', [[/./, hatOptionsReply('en')]]) } });
  const evals = []; page.on('request', (r) => { if (r.url().includes('/api/eval')) evals.push(r.postData() || ''); });
  await send(page, 'add a hi-hat on top');
  await page.waitForSelector('.va-vol', { timeout: 8000 });
  assert.strictEqual(await page.locator('.va-vol').count(), 3);
  assert.ok(await page.isChecked('input[data-va="match"]'), 'Match loudness is ON by default');
  const listen = async (k) => { evals.length = 0; await page.locator('[data-va="play"]').nth(k).click(); await page.waitForTimeout(500); return evals.pop() || ''; };
  const ampOf = (c) => (/d6 \$[^\n]*# amp ([\d.]+)/.exec(c) || [])[1];
  const onA = await listen(0), onB = await listen(1);
  assert.notStrictEqual(ampOf(onA), ampOf(onB), 'matched options get different compensation');
  await page.uncheck('input[data-va="match"]'); await page.waitForTimeout(300);
  const offB = await listen(1);
  assert.strictEqual(ampOf(offB), undefined, 'match off + 0 dB = plays as before 0.38');
  await page.check('input[data-va="match"]');
  // option volume -/+ with dB, saved on the option
  await page.locator('[data-va="vol+"]').nth(1).click(); await page.locator('[data-va="vol+"]').nth(1).click(); await page.waitForTimeout(300);
  assert.match(await page.locator('.va-vol output').nth(1).textContent(), /\+1\.0 dB/);
  const chat = (await song(page)).chat; assert.strictEqual(chat.find((m) => m.variantes).variantes[1].volumen_db, 1);
  // quiet warning with a suggested gain
  assert.ok(await page.locator('.va-quiet').count() >= 1, 'quiet option warns');
  assert.match(await page.locator('.va-quiet').first().textContent(), /\+\d+(\.\d)? dB/);
  // solo option / in mix
  await page.click('[data-va="solo-on"]'); await page.waitForTimeout(300);
  evals.length = 0; await page.locator('[data-va="play"]').nth(0).click(); await page.waitForTimeout(500);
  assert.match(evals.pop() || '', /d1 silence/, 'solo option silences the song');
  await page.click('[data-va="solo-off"]');
  // pick: the chosen volume goes into the track's mix
  await page.locator('[data-va="pick"]').nth(1).click(); await page.waitForTimeout(1200);
  const d6 = await track(page, 'd6');
  assert.strictEqual(d6.mix && d6.mix.vol, 1, 'picked option keeps its volume');
  console.log('ok option volume');
}

(async () => {
  const b = await chromium.launch();
  let bad = 0;
  for (const f of [mixCard, lowCutOnly, optionVolume]) { try { await f(b); } catch (e) { bad++; console.error('FAIL', f.name, e.message.split('\n').slice(0, 6).join('\n')); } }
  await b.close();
  process.exit(bad ? 1 : 0);
})();
