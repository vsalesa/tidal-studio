// Estimación de volumen percibido (0.38) para las opciones A/B y la tarjeta de mezcla. Sin DOM ni audio: sale del código
// de la pista (gain, sonido, densidad de eventos) y de su mezcla en dB. Es una ESTIMACIÓN («estimado»); el análisis real
// con SuperDirt llega en 0.43. Sirve para: (1) igualar el volumen de las opciones («Igualar volumen»), (2) avisar de que una
// opción apenas se oirá en la mezcla y (3) dibujar el medidor y el espectro estimado de la tarjeta de mezcla.

export const REF_DB = -18;           // una pista con gain 1, 4 eventos por ciclo y peso 0 ≈ -18 dB (referencia)
export const METER_MIN = -48, METER_MAX = 0;
export const MATCH_MAX = 9;          // lo máximo que se compensa una opción (dB)
export const QUIET_DIFF = -12;       // por debajo de esto respecto a la mezcla, «apenas se oye»
export const TARGET_DIFF = -6;       // hasta dónde se sube al aplicar la sugerencia
export const VOL_STEP = 0.5, VOL_LIM = 12;

// Peso por tipo de sonido (dB de volumen percibido a igual gain): graves pesan más, platillos menos
const WEIGHTS = [
  [/^(bd|kick|808bd|clubkick|808|sub|bass|superchip|bassfoo|jvbass|jungbass|moog|supersaw|superfm)/i, 2],
  [/^(hh|hc|ho|oh|cr|cp?hat|hat|shaker|tambourine|rim|click|sh)\b|^(hh|hc|ho|oh|cr)\d*$/i, -6],
  [/^(sn|cp|clap|snare|rm|tom|lt|mt|ht)/i, 0],
  [/^(superpiano|superhoover|pad|superpad|chord|superreese|supersquare)/i, -1],
];
const NOTE_BASS = /\bn\s+"[^"]*\b[a-g][sf#]?([0-2])\b/i;   // notas en octavas 0-2 = graves

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export const round5 = (v) => Math.round(v * 2) / 2;
export const gainDb = (g) => (g > 0 ? 20 * Math.log10(g) : -60);

// Eventos por ciclo del primer patrón de texto (aprox.: cuenta palabras no vacías y sus *n)
export function eventCount(code) {
  const m = /\b(?:s|sound|n|note)\s+"([^"]*)"/.exec(String(code || ""));
  if (!m) return 4;
  let n = 0;
  for (const raw of m[1].replace(/[[\]<>(),]/g, " ").split(/\s+/)) {
    if (!raw || raw === "~" || raw === "-") continue;
    const mult = /\*(\d+(?:\.\d+)?)/.exec(raw);
    n += mult ? +mult[1] : 1;
  }
  return Math.max(n, 1);
}
export function soundOf(code) {
  const m = /\b(?:s|sound)\s+"\s*[[<(]*\s*([A-Za-z0-9_.]+)/.exec(String(code || ""));
  return m ? m[1] : "";
}
function weightOf(code) {
  const snd = soundOf(code);
  for (const [re, w] of WEIGHTS) if (re.test(snd)) return w;
  return NOTE_BASS.test(String(code || "")) ? 2 : 0;
}
function codeGain(code) {
  const m = [...String(code || "").matchAll(/#\s*gain\s+(-?\d+(?:\.\d+)?)/g)].pop();
  return m ? +m[1] : 1;
}
// dB estimados de UNA pista (mixDb = volumen de la mezcla de esa pista en dB)
export function trackLoudness(code, mixDb = 0) {
  const dens = 10 * Math.log10(clamp(eventCount(code) / 4, 0.25, 4)) * 0.5;
  return REF_DB + weightOf(code) + gainDb(codeGain(code)) + dens + (+mixDb || 0);
}
export const sumDb = (list) => { const l = list.filter((x) => Number.isFinite(x)); return l.length ? 10 * Math.log10(l.reduce((a, d) => a + Math.pow(10, d / 10), 0)) : -Infinity; };

const mixVol = (t) => (t && t.mix && +t.mix.vol) || 0;

// Lo que suma una opción: las pistas que cambia (nuevas o existentes), con su mezcla actual
export function optionLoudness(v, state) {
  const ps = (v && v.cambios && v.cambios.pistas) || [];
  if (!ps.length) return null;
  return sumDb(ps.map((p) => trackLoudness(p.codigo, mixVol((state.tracks || []).find((t) => t.id === p.id)))));
}
// Lo que suena sin la opción: el resto de pistas (sin silenciar), más el master
export function mixLoudness(state, exceptIds = []) {
  const gone = new Set(exceptIds);
  const master = (state.master && +state.master.vol) || 0;
  const solo = (state.tracks || []).some((t) => t.solo);
  return sumDb((state.tracks || []).filter((t) => !gone.has(t.id) && !t.muted && (!solo || t.solo)).map((t) => trackLoudness(t.code, mixVol(t) + master)));
}

// Compensación por opción para que todas suenen igual de fuerte: hacia la media de las opciones (sin pasarse de MATCH_MAX)
export function matchOffsets(levels) {
  const ok = levels.filter((x) => Number.isFinite(x));
  if (ok.length < 2) return levels.map(() => 0);
  const target = ok.reduce((a, b) => a + b, 0) / ok.length;
  return levels.map((x) => (Number.isFinite(x) ? round5(clamp(target - x, -MATCH_MAX, MATCH_MAX)) : 0));
}

// Aviso «apenas se oirá»: diferencia (dB) de la opción respecto a la mezcla. null si se oye bien
export function quietWarning(optionDb, mixDb) {
  if (!Number.isFinite(optionDb) || !Number.isFinite(mixDb)) return null;
  const diff = optionDb - mixDb;
  if (diff >= QUIET_DIFF) return null;
  return { diff: Math.round(diff * 10) / 10, suggest: clamp(Math.ceil((TARGET_DIFF - diff) * 2) / 2, 0.5, VOL_LIM) };
}

// Igualar volumen solo se activa solo en mensajes NUEVOS (llevan vaMatch: true al crearse); un chat anterior a 0.38 suena como antes
export const prefsFor = (m, solo = false) => ({ match: !!m && m.vaMatch === true, solo: !!solo });
export const DEFAULT_PREFS = { match: true, solo: false };
// Volumen de cada opción. `v.volumen_db` es lo que guarda la opción (0.38); las opciones antiguas no lo tienen = 0 dB.
// prefs: { match, solo }. Con match apagado y sin volumen, total = 0: suena exactamente como antes de 0.38.
export function optionGains(m, state, prefs = DEFAULT_PREFS) {
  const vs = (m && m.variantes) || [];
  const base = vs.map((v) => optionLoudness(v, state));
  const off = prefs.match ? matchOffsets(base) : vs.map(() => 0);
  const ids = (v) => ((v.cambios && v.cambios.pistas) || []).map((p) => p.id);
  return vs.map((v, k) => {
    const user = clamp(round5(+v.volumen_db || 0), -VOL_LIM, VOL_LIM), total = round5(user + off[k]);
    const level = base[k] == null ? null : base[k] + total;
    return { user, match: off[k], total, level, quiet: level == null ? null : quietWarning(level, mixLoudness(state, ids(v))) };
  });
}
// 0..1 para el medidor
export const meterFrac = (db) => (Number.isFinite(db) ? clamp((db - METER_MIN) / (METER_MAX - METER_MIN), 0, 1) : 0);

// Espectro ESTIMADO de una pista (tarjeta de mezcla): 24 bandas en escala log, de 40 Hz a 12 kHz, en dB relativos.
// Forma base según el sonido (graves, medios, agudos) + ecualizador (eqlow/eqmid/eqhigh) + volumen.
export const EQ_FREQS = { low: 200, mid: 1000, high: 4000 };
export function eqResponse(mix, f) {
  // suma de tres filtros suaves: low shelf (200 Hz), campana (1 kHz), high shelf (4 kHz) — solo para dibujar
  const lg = Math.log2(f);
  const sh = (fc, dir) => 1 / (1 + Math.exp(dir * 2.2 * (lg - Math.log2(fc))));
  const bell = Math.exp(-Math.pow((lg - Math.log2(EQ_MID_C)) / 1.2, 2));
  return (mix.low || 0) * sh(EQ_FREQS.low, 1) + (mix.mid || 0) * bell + (mix.high || 0) * sh(EQ_FREQS.high, -1);
}
const EQ_MID_C = EQ_FREQS.mid;
const SHAPES = { low: [0, -6, -14], mid: [-8, 0, -8], high: [-16, -8, 0] };
export function spectrumEstimate(code, mix = {}, n = 24) {
  const w = weightOf(code), snd = soundOf(code);
  const kind = w >= 2 || /^(bd|kick|bass|sub)/i.test(snd) ? "low" : w <= -6 ? "high" : "mid";
  const sh = SHAPES[kind];
  const out = [];
  for (let i = 0; i < n; i++) {
    const f = 40 * Math.pow(12000 / 40, i / (n - 1)), lg = Math.log2(f);
    const pos = clamp((lg - Math.log2(40)) / (Math.log2(12000) - Math.log2(40)), 0, 1) * 2;   // 0..2 = grave..agudo
    const j = Math.min(1, Math.floor(pos)), t = pos - j;
    out.push(sh[j] * (1 - t) + sh[j + 1] * t + eqResponse(mix, f) + (mix.vol || 0));
  }
  return out;
}
