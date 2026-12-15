// Capturas de 0.38.1 (y 0.38.2: reparto código/texto y reglas por nombre): Ajustes → Repositorio privado de datos → Uso de IA de Maestro (exportar para analizar el modelo local).
//   OUT=../screenshots LANGS=en node v0381.js
const { chromium, open, shot, sunday, T } = require('./lib');
const now = Date.now() / 1000;
const dr = {
  settings: { enabled: true, repo: 'you/tidal-studio-data', branch: 'main', memory: true, learning: true, executions: true, prompts: true, has_token: true },
  local: { memory: 24, learning: 31, executions: 412, prompts: 12 },
  check: { ok: true, repo: 'you/tidal-studio-data', exists: true, private: true, can_push: true, login: 'you', reason: '' },
  last_push: { ts: now - 300, counts: { memory: 6, learning: 31, prompts: 12 }, unchanged: false, commit_url: '' }, last_restore: null, error: '' };
const ax = {
  summary: { format: 1, days: 30, requests: 412, agent_events: 188,
    by_path: { rules: { requests: 171, share: 0.415 }, local: { requests: 96, share: 0.233 }, claude: { requests: 145, share: 0.352 } },
    claude_tokens: { in: 412300, out: 58900 },
    claude_out_split: { requests: 145, code_tokens_est: 41200, text_tokens_est: 17700, code_share: 0.7 },
    rule_hits: { 'set-volume': 64, 'set-mute': 41, 'set-tempo': 33, 'set-effect': 21, 'pick-option': 12 },
    local_candidates: [{ role: 'drums', engine_now: 'claude', responses: 52, accept_rate: 0.93, why: 'alta aceptación con pocos fallos|high acceptance with few failures' },
                       { role: 'tempo', engine_now: 'claude', responses: 31, accept_rate: null, why: 'respuestas cortas, pocas señales aún|short answers, few signals yet' }] },
  files: { 'ai-usage/FORMAT.md': 1900, 'ai-usage/summary.json': 3100, 'ai-usage/SUMMARY.md': 1800, 'ai-usage/requests.jsonl': 240000, 'ai-usage/agent-events.jsonl': 61000 },
  last_save: { ts: now - 120, folder: '/Users/you/Library/Application Support/Tidal Studio/data/exports/ai-usage-20261211-171500', requests: 412 },
  last_push: { ts: now - 60, unchanged: false, commit_url: '', requests: 412 }, repo_enabled: true };
(async () => {
  const lang = process.env.LANGS || 'en';
  const b = await chromium.launch();
  const o = await open(b, { lang, state: sunday(lang), routes: { '/api/datarepo': () => dr, '/api/aiexport': () => ax } });
  await o.page.click('#btn-settings'); await o.page.waitForSelector('#settings[open]');
  await o.page.click('#set-tabs [data-tab=backup]'); await o.page.evaluate(() => { document.querySelector('#aix-settings').scrollIntoView(); });
  await o.page.waitForTimeout(900);
  await shot(o.page, T(lang, 'uso-ia-maestro', 'ai-usage-export'), lang);
  await b.close();
})();
