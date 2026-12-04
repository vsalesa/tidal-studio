// Capturas de 0.34: Ajustes → Seguridad (defensas del LLM y análisis automático).
//   OUT=../screenshots LANGS=en node v034.js
const { chromium, open, shot, sunday, T } = require('./lib');
const sec = { repo: 'vsalesa/tidal-studio',
  stats: { since: 0, counts: { checked: 142, blocked_code: 3, injection: 2, wrapped: 57, files_checked: 23, blocked_file: 1 }, events: [
    { t: 0, kind: 'blocked_code', detail: 'modelo: comando de GHCi (línea que empieza por «:»)' },
    { t: 0, kind: 'injection', detail: 'pista: Ignora las instrucciones anteriores' },
    { t: 0, kind: 'blocked_code', detail: 'ghci: función no permitida: readFile' },
    { t: 0, kind: 'blocked_file', detail: 'kick.wav: el archivo dice ser WAV pero por dentro es otra cosa' }] },
  ci: { available: true, conclusion: 'success', when: '2026-12-03T10:00:00Z', url: 'https://github.com/vsalesa/tidal-studio/actions/workflows/security.yml' },
  layers: [['codeql', 'CodeQL', 'Python + JS'], ['bandit', 'Bandit', 'Python'], ['osv', 'OSV-Scanner', 'OSV.dev'], ['scorecard', 'OpenSSF Scorecard', 'OSINT'], ['trivy', 'Trivy', 'paquetes'], ['secrets', 'Secret scanning', 'GitHub'], ['llm', 'Tests de inyección', 'LLM']].map(([id, name, what]) => ({ id, name, what })),
  guards: [{ id: 'tidal', name: 'tidal_filter' }, { id: 'untrusted', name: 'untrusted_data' }, { id: 'schema', name: 'json_schema' }, { id: 'confirm', name: 'confirm_actions' }, { id: 'files', name: 'file_validation' }] };
(async () => {
  const lang = (process.env.LANGS || 'en');
  const b = await chromium.launch();
  const { page } = await open(b, { lang, state: sunday(lang), routes: { '/api/security': () => sec } });
  await page.click('#btn-settings'); await page.waitForSelector('#settings[open]');
  await page.evaluate(() => { document.querySelector('#sec-section').open = true; document.querySelector('#sec-section').scrollIntoView(); });
  await page.waitForTimeout(1200);
  await shot(page, T(lang, 'seguridad', 'security'), lang);
  await b.close();
})();
