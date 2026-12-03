// Web samples + Maestro options shots (EN+ES). OUT=../screenshots LANGS=en,es node v031-more.js
const { chromium, open, shot, sunday, T } = require('./lib');
const reply = (body) => ({ __delay: 300, body });
async function ask(page, txt) { await page.fill('#chat-input', txt); await page.press('#chat-input', 'Enter'); await page.waitForTimeout(1800); await page.evaluate(() => window.scrollTo(0, 0)); }
const scenes = {
  async 'web-samples'(b, lang) {
    const cand = (title, author, lic, dur) => ({ title, author, license: lic, license_name: lic, duration: dur, source: 'freesound', url: 'https://freesound.org/', preview: '' });
    const r = { mensaje: T(lang, 'Voy a buscar un cowbell y un crepitar de vinilo en internet, con licencia libre.', "I'll look for a cowbell and a vinyl crackle on the internet, with a free license."),
      descargas: [
        { nombre: 'cowbell', busqueda: 'cowbell', estado: 'descargado', elegido: 0, candidatos: [cand('Cowbell hit 808', 'drumroom', 'CC0', 1.2)], por_que: T(lang, 'Un cencerro para animar el groove.', 'A cowbell to liven up the groove.') },
        { nombre: 'vinyl', busqueda: 'vinyl crackle', estado: 'descargado', elegido: 0, candidatos: [cand('Vinyl crackle loop', 'tapehiss', 'CC BY 4.0', 8)], por_que: T(lang, 'Textura lo-fi de fondo.', 'Lo-fi texture in the background.') }] };
    const r2 = { mensaje: T(lang, 'Un piano de cola es un paquete grande. ¿Lo descargo?', 'A grand piano is a big pack. Shall I download it?'),
      descargas: [{ nombre: 'grandpiano', busqueda: 'grand piano', estado: 'permiso', elegido: 0, candidatos: [{ title: 'Salamander Grand Piano', author: 'A. Salamander', license: 'CC BY 3.0', license_name: 'CC BY 3.0', source: 'pack', files: 88, bytes: 41000000, url: 'https://freesound.org/' }], por_que: T(lang, 'El sonido de piano más realista que hay libre.', 'The most realistic free piano sound.') }] };
    let n = 0;
    const { page } = await open(b, { lang, state: sunday(lang), routes: { '/api/chat': () => reply(n++ ? r2 : r) } });
    await ask(page, T(lang, 'Añade un cowbell y un crepitar de vinilo', 'Add a cowbell and a vinyl crackle'));
    await shot(page, T(lang, 'samples-web', 'web-samples'), lang);
    await page.click('#btn-clear-chat').catch(() => {}); await page.waitForTimeout(500);
    await ask(page, T(lang, 'Quiero un piano de cola', 'I want a grand piano'));
    await shot(page, T(lang, 'samples-web-permiso', 'web-samples-ask'), lang);
  },
  async options(b, lang) {
    const v = (t, d, c, code) => ({ titulo: t, descripcion: d, concepto: c, cambios: { pistas: [{ id: 'd6', nombre: T(lang, 'Melodía', 'Lead'), tipo: 'melodia', codigo: code }] } });
    const r = { mensaje: T(lang, 'Aquí tienes tres melodías distintas: escúchalas sobre tu canción y elige.', 'Here are three different melodies: listen to them over your song and pick one.'),
      variantes: [
        v(T(lang, 'Melodía suave', 'Soft melody'), T(lang, 'Notas largas que respiran sobre los acordes.', 'Long notes that breathe over the chords.'), T(lang, 'Legato', 'Legato'), 'n "<c5 e5 g5 e5>" # s "superpiano" # legato 1 # room 0.4'),
        v(T(lang, 'Melodía saltarina', 'Bouncy melody'), T(lang, 'Corcheas con síncopa: más movimiento.', 'Syncopated eighths: more movement.'), T(lang, 'Síncopa', 'Syncopation'), 'n "c5 ~ e5 g5 ~ e5 c5 ~" # s "supersaw" # lpf 2000'),
        v(T(lang, 'Arpegio', 'Arpeggio'), T(lang, 'Las notas del acorde, una a una, rápidas.', 'Chord notes one by one, fast.'), T(lang, 'Arpegio', 'Arpeggio'), 'n "c4 e4 g4 c5*2" # s "superpiano" # gain 0.9')] };
    const { page } = await open(b, { lang, state: sunday(lang), routes: { '/api/chat': () => reply(r) } });
    await ask(page, T(lang, 'Añade una melodía', 'Add a melody'));
    await page.locator('[data-va="play"]').nth(1).click(); await page.waitForTimeout(900);
    await shot(page, T(lang, 'opciones-maestro', 'maestro-options'), lang);
    await page.locator('[data-va="pick"]').nth(1).click(); await page.waitForTimeout(1200);
    await shot(page, T(lang, 'opciones-maestro-elegida', 'maestro-options-picked'), lang);
  },
};
(async () => {
  const langs = (process.env.LANGS || 'en').split(','); const b = await chromium.launch();
  const names = process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(scenes);
  for (const n of names) for (const l of langs) { try { await scenes[n](b, l); } catch (e) { console.error('FAIL', n, l, e.message.split('\n')[0]); } }
  await b.close();
})();
