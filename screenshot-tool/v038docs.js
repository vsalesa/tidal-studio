// Screens of older sections of the README that no other script takes (File menu, errors, ideas, mix badges, token savings, instrument
// library, courses...). OUT=../screenshots LANGS=en,es SONGS=<folder with live-set.tidal> node v038docs.js [scene ...]
const { chromium, open, shot, sunday, T, reveal, showTrack, startCourse } = require('./lib');
const fs = require('fs'), os = require('os');
// Private scratch dir (not a fixed name in the shared temp dir); SONGS may still be given by the caller
const SCRATCH = process.env.SONGS ? null : fs.mkdtempSync(require('path').join(os.tmpdir(), 'ts-shots-'));
const SONGS = process.env.SONGS || SCRATCH;
const tab = (page, t) => page.click(`.tab[data-tab="${t}"]`);

const blank = { bpm: 120, name: '', step: 'libre', tracks: [], chat: [], options: [], ideas: [], learnedMusic: [], offline: false };
async function apply(page, n) {
  for (let i = 0; i < n; i++) {
    await page.click('#course-dock [data-cs="apply"]'); await page.waitForTimeout(900);
    await page.click('#course-dock [data-cs="next"]'); await page.waitForTimeout(500);
  }
}

const scenes = {
  async file(b, lang) {
    const file = SONGS + '/live-set.tidal';
    if (!fs.existsSync(file)) fs.writeFileSync(file, '-- tidal-studio: {"name": "live-set", "bpm": 128}\nsetcps (128/60/4)\nd1 $ s "bd*4"\nd2 $ s "hh*8" # gain 0.9\n');
    const { page } = await open(b, { lang, state: sunday(lang, { bpm: 128 }), routes: { '/api/file/dialog': () => ({ path: file }) } });
    await page.keyboard.press('Control+o'); await page.waitForTimeout(1500);
    await page.click('#btn-file'); await page.waitForTimeout(500);
    await shot(page, T(lang, 'archivo-menu', 'file-menu'), lang);
    await page.keyboard.press('Escape'); await page.mouse.click(700, 700); await page.waitForTimeout(300);
    await shot(page, T(lang, 'archivo-abierto', 'file-open'), lang);
    await page.fill('#bpm', '132'); await page.$eval('#bpm', (x) => x.dispatchEvent(new Event('change'))); await page.waitForTimeout(400);
    await page.click('#btn-file'); await page.waitForTimeout(300);
    await page.click('[data-f="close"]'); await page.waitForTimeout(700);
    await shot(page, T(lang, 'archivo-sin-guardar', 'file-unsaved'), lang);
  },
  async 'clear-errors'(b, lang) {
    const st = sunday(lang, { selected: 'd2' }); st.tracks[1].code = 's "~ cp ~ cp" # room 0.4';
    st.tracks[1].error = T(lang, 'Variable no definida: romm\nSugerencia: ¿quisiste decir «room»?', 'Variable not in scope: romm :: Pattern Double -> ControlPattern\nSuggested fix: Perhaps use \'room\'');
    st.tracks[1].errorCode = 's "~ cp ~ cp" # romm 0.4'; st.tracks[1].help = { open: true, auto: true };
    const { page } = await open(b, { lang, state: st });
    await showTrack(page, 'd2'); await page.waitForTimeout(500);
    await shot(page, T(lang, 'borrar-errores', 'clear-errors'), lang);
  },
  async 'dismiss-ideas'(b, lang) {
    const { page } = await open(b, { lang, state: sunday(lang) });
    await page.click('#ideas [data-a="dismiss"]'); await page.waitForTimeout(700);
    await shot(page, T(lang, 'descartar-ideas', 'dismiss-ideas'), lang);
  },
  async 'effects-toggle'(b, lang) {
    const { page } = await open(b, { lang, state: sunday(lang, { selected: 'd2' }) });
    await showTrack(page, 'd2');
    await page.click('#tracks .track[data-id="d2"] .fx-sw'); await page.waitForTimeout(700);
    await shot(page, T(lang, 'efectos-alternar-pistas', 'effects-toggle-tracks'), lang);
  },
  async 'mix-badge'(b, lang) {
    const { page } = await open(b, { lang, state: sunday(lang, { selected: 'd4' }) });
    await showTrack(page, 'd4'); await page.waitForTimeout(400);
    await shot(page, T(lang, 'etiqueta-mezcla-pistas', 'mix-badge-tracks'), lang);
    await tab(page, 'blocks'); await page.waitForTimeout(900);
    await shot(page, T(lang, 'etiqueta-mezcla-bloques', 'mix-badge-blocks'), lang);
  },
  async 'token-savings'(b, lang) {
    const LAYERS = [{ id: 'rules', es: 'Reglas locales', en: 'Local rules' }, { id: 'index', es: 'Índice de canciones (SQLite)', en: 'Song index (SQLite)' }, { id: 'library', es: 'Tu biblioteca', en: 'Your library' },
      { id: 'skills', es: 'Skills', en: 'Skills' }, { id: 'llm', es: 'LLM', en: 'LLM' }, { id: 'validate', es: 'Validación (candados)', en: 'Validation (locks)' }];
    const req = (id, text, ago, by, ms, tin, tout) => ({ id, text, t: Date.now() / 1000 - ago, done: true, answered_by: by, total_ms: ms, steps: [],
      layers: { rules: { status: by === 'rules' ? 'hit' : 'pass', ms: 1 }, index: { status: 'pass', ms: 3 }, library: { status: 'pass', ms: 4 }, skills: { status: 'pass', ms: 9 },
        llm: by === 'llm' ? { status: 'hit', ms, calls: 1, tokens_in: tin, tokens_out: tout, cached: 2000, note: 'Claude' } : { status: 'skip' }, validate: { status: 'pass' } } });
    const savings = { sent: 12400, avoided: 30800, avoided_skills: 21000, avoided_local: 9800, free_local_model: 2100, share: 0.72, local_requests: 3, avg_llm_tokens: 3300, avg_is_measured: true };
    const monitor = () => ({ layers: LAYERS, requests: [req('a', T(lang, 'un bajo funky más saltarín', 'a funkier, bouncier bass'), 90, 'llm', 9800, 2900, 640), req('b', T(lang, 'sube el tempo a 120', 'set tempo to 120'), 40, 'rules', 12, 0, 0)],
      summary: { requests: 2, without_llm: 1, tokens: 3540, savings }, router: { local_answers: true, layers: { index: true, library: true, skills: true, loops: true }, max_tokens: 0, max_candidates: 4, index_hits: 3, confidence: 0.8 }, ai_timeout: 300, skills_mode: 'smart' });
    const days = [1, 2, 3, 4, 5, 6, 7].map((i) => ({ day: '2026-12-0' + i, cum_sent: 1500 * i, cum_avoided: 4300 * i }));
    const ledger = () => ({ baseline: [{ version: '0.38.0', requests: 59, without_llm: 41, share_without_llm: 0.69, tokens_per_llm_request: 3300, tokens_cached: 36000, ms_p50: 380, ms_p95: 21400, local_ms_p95: 12 }],
      recent: [
        ['un bajo funky más saltarín', 'llm', 9800, 2900, 640], ['sube el tempo a 120', 'rules', 12, 0, 0], ['más reverb en las palmas', 'llm', 8400, 2700, 410], ['quita el hi-hat', 'rules', 9, 0, 0]].map((r, i) => ({ id: 'h' + i, t: Date.now() / 1000 - i * 300,
        text: r[0], answered_by: r[1], total_ms: r[2], tokens_in: r[3], tokens_out: r[4], cached: r[3] ? 2000 : 0, version: '0.38.0', layers: { rules: { status: r[1] === 'rules' ? 'hit' : 'pass' } } })), latency: [], savings: { days, total: savings } });
    const { page } = await open(b, { lang, state: sunday(lang), routes: { '/api/monitor': monitor, '/api/ledger': ledger } });
    await page.click('#btn-monitor'); await page.waitForSelector('#monitor[open]'); await page.waitForTimeout(1500);
    await page.click('[data-mtab="hist"]'); await page.waitForTimeout(500);
    if (process.env.DBG) console.log(await page.evaluate(() => document.querySelector('.mn-pane.on').innerHTML.slice(0, 600)));
    await shot(page, 'token-savings', lang);
  },
  async instlib(b, lang) {
    const { page } = await open(b, { lang, state: sunday(lang) });
    const lib = async () => { await page.locator('button:has-text("600+")').first().click(); await page.waitForSelector('#il-q', { timeout: 15000 }); await page.waitForTimeout(1500); };
    await lib();
    await page.click('.il-cat[data-cat]:nth-of-type(3)').catch(() => {}); await page.waitForTimeout(1200);
    await shot(page, T(lang, 'biblioteca-instrumentos', 'instlib-browse'), lang);
    await page.fill('#il-q', T(lang, 'contrabajo', 'double bass')); await page.waitForTimeout(1500);
    await page.locator('.il-item, .il-card').first().click().catch(() => {}); await page.waitForTimeout(1200);
    await shot(page, T(lang, 'biblioteca-buscar', 'instlib-search'), lang);
    await page.click('[data-view="engines"]'); await page.waitForTimeout(1200);
    await shot(page, T(lang, 'biblioteca-motores', 'instlib-engines'), lang);
    await page.click('[data-view="import"]'); await page.waitForTimeout(1200);
    await shot(page, T(lang, 'biblioteca-importar', 'instlib-import'), lang);
    await page.fill('#il-q', T(lang, 'clavecín', 'harpsichord')); await page.waitForTimeout(1500);
    await page.locator('.il-item, .il-card').first().click().catch(() => {}); await page.waitForTimeout(1000);
    await page.click('[data-a="pin"]').catch(() => {}); await page.waitForTimeout(500);
    await shot(page, T(lang, 'biblioteca-fijado', 'instlib-pinned'), lang);
    await page.keyboard.press('Escape'); await page.waitForTimeout(700);
    await shot(page, T(lang, 'biblioteca-fijado-fila', 'instlib-pinned-row'), lang);
  },
  async 'instlib-wikimedia'(b, lang) {
    const photos = ['harpsichord', 'piano', 'celesta', 'dulcimer', 'harp', 'music_box'].map((n, i) => ({ title: 'File:Harpsichord ' + (i + 1) + '.jpg', author: ['Wikimedia user', 'Photo author'][i % 2], license: ['CC BY-SA 4.0', 'CC BY 2.0', 'CC0'][i % 3], thumb: '/img/instruments/' + n + '.jpg' }));
    const { page } = await open(b, { lang, state: sunday(lang), routes: { '/api/instruments/photos': () => ({ photos }) } });
    await page.locator('button:has-text("600+")').first().click(); await page.waitForSelector('#il-q', { timeout: 15000 }); await page.waitForTimeout(1200);
    await page.fill('#il-q', T(lang, 'clavecín', 'harpsichord')); await page.waitForTimeout(1500);
    await page.locator('.il-item, .il-card').first().click(); await page.waitForTimeout(1000);
    await page.click('[data-a="wm-open"]'); await page.waitForTimeout(1500);
    await shot(page, T(lang, 'biblioteca-wikimedia', 'instlib-wikimedia'), lang);
  },
  async 'courses-latin'(b, lang) {
    const { page } = await open(b, { lang, state: blank });
    await page.click('#btn-courses'); await page.waitForSelector('#courses .cs-card', { timeout: 8000 }); await page.waitForTimeout(800);
    await shot(page, T(lang, 'cursos-latinos', 'courses-latin'), lang);
  },
  async 'course-tradition'(b, lang) {
    const { page } = await open(b, { lang, state: blank });
    await startCourse(page, 'salsa');
    await shot(page, T(lang, 'curso-tradicion', 'course-tradition'), lang);
  },
  async 'course-skill-step'(b, lang) {
    const { page } = await open(b, { lang, state: blank });
    await startCourse(page, 'salsa');
    await apply(page, 3);
    await shot(page, T(lang, 'curso-skill-paso', 'course-skill-step'), lang);
  },
  // Import a song from audio: the separator and the audio-to-MIDI job are faked in the browser (the MIDI is examples/sunset-groove.mid)
  async 'import-audio'(b, lang) {
    const path = require('path'), os = require('os');
    const MID = fs.readFileSync(path.join(__dirname, '..', '..', 'examples', 'sunset-groove.mid')).toString('base64');
    const wav = path.join(SCRATCH || fs.mkdtempSync(path.join(os.tmpdir(), 'ts-shots-')), 'sunset-groove.wav'); fs.copyFileSync(path.join(__dirname, 'my_kick.wav'), wav);
    let polls = 0; const HOLD = 4;
    const routes = {
      '/api/import/audio': () => ({ id: 'job1' }),
      '/api/import/audio/status': () => ({ ready: true, msst: true, accel: 'mps', upgrade: false }),
      '/api/import/audio/job': () => (++polls <= HOLD ? { state: 'running', pct: 38, msg: 'Separando instrumentos con MSST (SCNet XL)… 0:38|Separating instruments with MSST (SCNet XL)… 0:38' }
        : { state: 'done', midi: MID }),
    };
    const { page } = await open(b, { lang, state: sunday(lang), routes });
    await page.click('#btn-file'); await page.waitForTimeout(300);
    await page.click('#file-pop [data-f="import"]'); await page.waitForTimeout(500);
    await page.setInputFiles('#np-body .imp-drop input', wav); await page.waitForSelector('.np-choices', { timeout: 10000 }); await page.waitForTimeout(500);
    await shot(page, T(lang, 'importar-separador', 'import-separator'), lang);
    await page.click('.np-choice[data-e="msst"]'); await page.waitForSelector('.imp-bar', { timeout: 10000 }); await page.waitForTimeout(1500);
    await shot(page, T(lang, 'importar-audio-msst', 'import-audio-msst'), lang);
    await page.waitForSelector('.imp-window', { timeout: 30000 }); await page.waitForTimeout(1500);
    await shot(page, T(lang, 'importar-audio', 'import-audio-result'), lang);
    await shot(page, T(lang, 'importar-resultado', 'import-result'), lang);
    await page.click('[data-a="study"]'); await page.waitForTimeout(3500);
    await shot(page, T(lang, 'importar-estudio', 'import-studio'), lang);
  },
  // Plugin updates (the plugin list is the real one; only its update state is edited on the way to the browser)
  async 'plugin-updates'(b, lang) {
    for (const state of ['available', 'updated']) {
      const { page } = await open(b, { lang, state: sunday(lang) });
      await page.route('**/api/skills*', async (route) => {
        const r = await route.fetch(); const j = await r.json();
        for (const p of j.plugins || []) p.update = state === 'available' ? { available: true, remote_version: '1.3.0', remote_commit: 'a1b2c3d' } : { available: false, just_updated: true };
        await route.fulfill({ response: r, json: j });
      });
      await page.click('#btn-skills'); await page.waitForTimeout(1200);
      await page.click('[data-sktab="plugins"]'); await page.waitForTimeout(800);
      await shot(page, state === 'available' ? T(lang, 'plugin-actualizar', 'plugin-update') : T(lang, 'plugin-actualizado', 'plugin-updated'), lang);
      await page.close();
    }
  },
  async 'courses-real-drummer'(b, lang) {
    const { page } = await open(b, { lang, state: blank });
    await page.click('#btn-courses'); await page.waitForSelector('#courses .cs-card', { timeout: 8000 }); await page.waitForTimeout(800);
    await shot(page, T(lang, 'cursos-baterista-real', 'courses-real-drummer'), lang);
  },
  // The Groove MIDI Dataset is downloaded on demand: its answer is faked with a short hand-written drummer (same shape as the server's)
  async 'real-drummer'(b, lang) {
    const g = (arr) => '"' + arr.join(' ') + '"';
    const tracks = [
      { id: 'd1', nombre: T(lang, 'Bombo (baterista real)', 'Kick (real drummer)'), tipo: 'percusion', codigo: 's "[bd ~ ~ ~ ~ ~ ~ ~ bd ~ ~ bd ~ ~ ~ ~]" # gain ' + g(['0.98', '0.85', '0.9', '0.93']) },
      { id: 'd2', nombre: T(lang, 'Caja y aro (baterista real)', 'Snare and rimshot (real drummer)'), tipo: 'percusion', codigo: 's "[~ ~ ~ ~ sd ~ ~ sd ~ ~ ~ ~ sd ~ ~ ~]" # gain ' + g(['0.8', '0.62', '0.74']) + ' # nudge ' + g(['0.01', '-0.006', '0.004']) },
      { id: 'd3', nombre: T(lang, 'Hi-hat (baterista real)', 'Hi-hat (real drummer)'), tipo: 'percusion', codigo: 's "hh*16" # gain ' + g(['0.6', '0.45', '0.52', '0.41']) + ' # nudge ' + g(['0', '0.008', '-0.004', '0.006']) },
    ];
    const { page } = await open(b, { lang, state: blank, routes: { '/api/courses/reference': () => ({ tracks }) } });
    await startCourse(page, 'merengue');
    await shot(page, T(lang, 'curso-baterista-real', 'course-real-drummer'), lang);
    await page.click('[data-ref="add"]'); await page.waitForTimeout(2500);
    await shot(page, T(lang, 'baterista-real-en-cancion', 'real-drummer-in-song'), lang);
  },
  async 'course-my-example'(b, lang) {
    const { page } = await open(b, { lang, state: blank });
    await startCourse(page, 'bossa');
    await page.setInputFiles('#cs-mine-file', require('path').join(__dirname, '..', '..', 'examples', 'sunset-groove.mid')); await page.waitForTimeout(3000);
    await shot(page, T(lang, 'curso-mi-ejemplo', 'course-my-example'), lang);
  },
};

module.exports = { scenes };
if (require.main === module) (async () => {
  const b = await chromium.launch();
  const langs = (process.env.LANGS || 'en').split(',');
  const names = process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(scenes);
  for (const n of names) for (const l of langs) {
    try { await scenes[n](b, l); } catch (e) { console.error('FAIL', n, l, e.message.split('\n').slice(0, 4).join(' | ')); }
  }
  await b.close();
})();
