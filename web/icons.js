// Iconos propios de Tidal Studio, dibujados a mano en SVG (24×24, trazo de 1.75 px).
// Usan "currentColor", así toman el color del texto donde se pongan.

const P = {
  logo: `<circle cx="12" cy="12" r="9.5"/><path d="M4 12c1.6 0 1.6-5 3.2-5s1.6 10 3.2 10 1.6-10 3.2-10 1.6 10 3.2 10 1.6-5 3.2-5"/>`,
  // categorías
  percusion: `<ellipse cx="12" cy="8" rx="8" ry="3"/><path d="M4 8v8c0 1.7 3.6 3 8 3s8-1.3 8-3V8"/><path d="M4 12.5l3 1.8M20 12.5l-3 1.8M9.5 15.5l2.5-2 2.5 2"/><path d="M15 3l4-1.5M9 3L5 1.5"/>`,
  bajo: `<path d="M2 12c2.5 0 2.5-6 5-6s2.5 12 5 12 2.5-12 5-12 2.5 6 5 6"/><path d="M2 21h20" opacity=".45"/>`,
  armonia: `<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M8 4v10M12 4v10M16 4v10"/><path d="M8 14v6M12 14v6M16 14v6" opacity=".45"/><rect x="6.6" y="4" width="2.8" height="6" rx=".6" fill="currentColor"/><rect x="14.6" y="4" width="2.8" height="6" rx=".6" fill="currentColor"/>`,
  melodia: `<path d="M9 18V5l11-2v12"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="15" r="2.5"/><path d="M9 9l11-2"/>`,
  textura: `<path d="M6.5 17a4 4 0 0 1-.4-8 5.5 5.5 0 0 1 10.7-1.4A4.5 4.5 0 0 1 17.5 17z"/><path d="M8 20.5h.01M12 21.5h.01M16 20.5h.01" stroke-width="2.5"/>`,
  efecto: `<circle cx="12" cy="13" r="7"/><path d="M12 13l3.5-3.5"/><path d="M12 3v1.5M3.5 8l1.3.8M20.5 8l-1.3.8"/><circle cx="12" cy="13" r="1.2" fill="currentColor"/>`,
  estructura: `<path d="M20 12a8 8 0 1 1-2.3-5.6"/><path d="M20 4v4.5h-4.5"/><path d="M12 8v4l2.5 2.5"/>`,
  fx: `<path d="M4 18L18 4M14 4h4v4"/><circle cx="7" cy="7" r="2"/><circle cx="17" cy="17" r="2"/>`,
  // acciones
  play: `<path d="M7 4.5v15l12-7.5z" fill="currentColor" stroke-linejoin="round"/>`,
  stop: `<rect x="6" y="6" width="12" height="12" rx="1.5" fill="currentColor"/>`,
  mute: `<path d="M4 9.5h3.5L12 5.5v13l-4.5-4H4z"/><path d="M16 9.5l5 5M21 9.5l-5 5"/>`,
  unmute: `<path d="M4 9.5h3.5L12 5.5v13l-4.5-4H4z"/><path d="M16 9a4.5 4.5 0 0 1 0 6M18.5 6.5a8 8 0 0 1 0 11"/>`,
  undo: `<path d="M9 14L4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>`,
  redo: `<path d="M15 14l5-5-5-5"/><path d="M20 9H9.5a5.5 5.5 0 0 0 0 11H13"/>`,
  mixer: `<path d="M6 3v18M12 3v18M18 3v18"/><rect x="3.5" y="13" width="5" height="3" rx="1" fill="currentColor"/><rect x="9.5" y="6" width="5" height="3" rx="1" fill="currentColor"/><rect x="15.5" y="10" width="5" height="3" rx="1" fill="currentColor"/>`,
  broom: `<path d="M14.5 3.5l-4 8"/><path d="M8 11.5h7l1.5 9h-10z"/><path d="M10 15.5v5M13 15.5v5"/>`,
  trash: `<path d="M4 7h16M9.5 7V4.5h5V7M6 7l1 13h10l1-13"/><path d="M10 11v5.5M14 11v5.5"/>`,
  plus: `<path d="M12 5v14M5 12h14"/>`,
  explain: `<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.6 10.8c.6.5 1 1.2 1 2V16h5.2v-.2c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z"/><path d="M12 7v3M12 12.5h.01" stroke-width="2"/>`,
  settings: `<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M4.9 4.9L7 7M17 17l2.1 2.1M2 12h3M19 12h3M4.9 19.1L7 17M17 7l2.1-2.1"/>`,
  maestro: `<circle cx="9" cy="7" r="3.5"/><path d="M2.5 21c0-4 2.9-6.5 6.5-6.5 1.6 0 3 .5 4.1 1.3"/><path d="M14 13l7.5-7.5"/><circle cx="14" cy="13" r="1.2" fill="currentColor"/><path d="M17 17.5l1 1 3-3"/>`,
  tracks: `<path d="M5 3v18M12 3v18M19 3v18"/><rect x="3" y="12" width="4" height="3" rx="1" fill="currentColor"/><rect x="10" y="6" width="4" height="3" rx="1" fill="currentColor"/><rect x="17" y="14" width="4" height="3" rx="1" fill="currentColor"/>`,
  // Maestro v2 (0.14): candados, escucha a ciegas y monitor de capas
  lock: `<rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8.5 10.5V7.5a3.5 3.5 0 0 1 7 0v3"/><path d="M12 14.5v2.5" stroke-width="2"/>`,
  unlock: `<rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8.5 10.5V7.5a3.5 3.5 0 0 1 6.8-1.2"/><path d="M12 14.5v2.5" stroke-width="2"/>`,
  ear: `<path d="M7 9.5a5 5 0 0 1 10 0c0 3-2.5 4-3.2 6-.5 1.6-1.3 3.5-3.3 3.5a3 3 0 0 1-3-2.5"/><path d="M10 9.5a2 2 0 0 1 4 0c0 1-.8 1.5-1.5 2"/>`,
  score: `<path d="M3 7h13M3 11h13M3 15h9"/><path d="M19 4v11.5"/><ellipse cx="17" cy="16.5" rx="2.2" ry="1.7"/><path d="M19 4l2.5 1.5"/>`,
  monitor: `<rect x="3" y="3" width="6" height="4.5" rx="1"/><rect x="15" y="3" width="6" height="4.5" rx="1"/><rect x="9" y="16.5" width="6" height="4.5" rx="1"/><path d="M6 7.5v3.5h12V7.5M12 11v5.5"/>`,
  code: `<path d="M8 7l-5 5 5 5M16 7l5 5-5 5M13.5 4l-3 16"/>`,
  log: `<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 9l3 3-3 3M12.5 15H17"/>`,
  send: `<path d="M4 12l16-8-6 16-3-7z"/><path d="M11 13l9-9"/>`,
  copy: `<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/>`,
  power: `<path d="M12 3v8"/><path d="M6.3 7a8 8 0 1 0 11.4 0"/>`,
  close: `<path d="M6 6l12 12M18 6L6 18"/>`,
  brain: `<path d="M9 4a3 3 0 0 0-3 3 3 3 0 0 0-2 5 3 3 0 0 0 2 5 3 3 0 0 0 6 1V5a2 2 0 0 0-3-1zM15 4a3 3 0 0 1 3 3 3 3 0 0 1 2 5 3 3 0 0 1-2 5 3 3 0 0 1-6 1"/>`,
  speaker: `<rect x="5" y="2.5" width="14" height="19" rx="2.5"/><circle cx="12" cy="14.5" r="3.5"/><circle cx="12" cy="7" r="1.3"/>`,
  dice: `<rect x="3.5" y="3.5" width="17" height="17" rx="3.5"/><circle cx="8.5" cy="8.5" r="1.3" fill="currentColor"/><circle cx="15.5" cy="15.5" r="1.3" fill="currentColor"/><circle cx="12" cy="12" r="1.3" fill="currentColor"/>`,
  wand: `<path d="M4 20L15 9"/><path d="M15 9l2-2" stroke-width="3"/><path d="M17 2.5v2M20.5 6h-2M19.5 3.5l-1.4 1.4M10 4v1.5M9.25 4.75h1.5M20 13v1.5M19.25 13.75h1.5"/>`,
  back: `<path d="M19 12H5M11 6l-6 6 6 6"/>`,
  folder: `<path d="M3 6.5A1.5 1.5 0 0 1 4.5 5h4l2 2.5h9A1.5 1.5 0 0 1 21 9v9.5a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 18.5z"/>`,
  blank: `<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/>`,
  steps: `<rect x="3" y="4" width="7" height="7" rx="1.5"/><rect x="14" y="4" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><path d="M14 17.5h7M17.5 14v7"/>`,
  // GitHub (icono genérico: nube con versiones, sin logotipos de marca)
  timeline: `<path d="M3 4v16"/><path d="M3 20h18" opacity=".45"/><rect x="5.5" y="5" width="4" height="3" rx="1" fill="currentColor"/><rect x="12.5" y="5" width="4" height="3" rx="1" fill="currentColor"/><rect x="8" y="10.5" width="7" height="3" rx="1" fill="currentColor"/><rect x="16" y="10.5" width="3" height="3" rx="1" fill="currentColor"/><path d="M14.5 3v15" stroke="currentColor" stroke-width="1.6"/>`,
  blocks: `<rect x="3" y="3" width="18" height="5" rx="1.2"/><rect x="6" y="10" width="15" height="4.5" rx="1.2"/><rect x="9" y="16.5" width="12" height="4.5" rx="1.2"/><path d="M4.5 8v10.5H9M4.5 12.2H6"/>`,
  library: `<path d="M4 4v16M8 4v16"/><path d="M12 5l3.5-1 4 15.5-3.5 1z"/><path d="M3 20h18" opacity=".45"/>`,
  loop: `<path d="M17 2.5l3 3-3 3"/><path d="M4 11.5v-2a4 4 0 0 1 4-4h12"/><path d="M7 21.5l-3-3 3-3"/><path d="M20 12.5v2a4 4 0 0 1-4 4H4"/>`,
  scissors: `<circle cx="6" cy="6" r="2.6"/><circle cx="6" cy="18" r="2.6"/><path d="M8.2 7.5L20 17M8.2 16.5L20 7"/>`,
  flask: `<path d="M9 3h6M10 3v6l-5 9a2 2 0 0 0 1.7 3h10.6a2 2 0 0 0 1.7-3l-5-9V3"/><path d="M7.5 15h9"/>`,
  wave: `<path d="M3 12h2M7 8v8M11 5v14M15 9v6M19 7v10M21 12h0"/>`,
  upload: `<path d="M12 15V4M7.5 8.5L12 4l4.5 4.5"/><path d="M4 15v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4"/>`,
  search: `<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L20 20"/>`,
  sliders: `<path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/><circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="18" r="2"/>`,
  cpu: `<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9.5" y="9.5" width="5" height="5" rx="1"/><path d="M9 3v3M15 3v3M9 18v3M15 18v3M3 9h3M3 15h3M18 9h3M18 15h3"/>`,
  rec: `<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4" fill="currentColor"/>`,
  file: `<path d="M6 3h8l4 4v13a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1z"/><path d="M14 3v4h4"/><path d="M8.5 12.5h7M8.5 16h5"/>`,
  save: `<path d="M5 4h11l3 3v12a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1z"/><path d="M8 4v4.5h7V4"/><rect x="8" y="13" width="8" height="7" rx=".6"/>`,
  download: `<path d="M12 4v11M7.5 10.5L12 15l4.5-4.5"/><path d="M4 15v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4"/>`,
  share: `<circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="6" r="2.5"/><circle cx="18" cy="18" r="2.5"/><path d="M8.2 10.8l7.6-3.6M8.2 13.2l7.6 3.6"/>`,
  cloud: `<path d="M7 18a4.5 4.5 0 0 1-.5-9 6 6 0 0 1 11.4-1.2A4.6 4.6 0 0 1 17.5 18z"/><path d="M12 15.5v-5M9.8 12.6L12 10.4l2.2 2.2"/>`,
  history: `<circle cx="6" cy="5" r="2"/><circle cx="6" cy="19" r="2"/><circle cx="18" cy="9" r="2"/><path d="M6 7v10M18 11c0 3-3.5 3.5-10 6.5"/>`,
  link: `<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>`,
  plugin: `<path d="M9 3.5v4M15 3.5v4"/><path d="M6.5 7.5h11v4a5.5 5.5 0 0 1-11 0z"/><path d="M12 17v3.5"/>`,
  skill: `<path d="M5 3.5h10.5L19 7v13.5H5z"/><path d="M15.5 3.5V7H19"/><path d="M12 10.2l1 2.1 2.3.3-1.7 1.6.4 2.3-2-1.1-2 1.1.4-2.3-1.7-1.6 2.3-.3z" fill="currentColor" stroke-width="1"/>`,
  course: `<path d="M3 5.5C5.5 4 8.5 4 12 6c3.5-2 6.5-2 9-.5V19c-2.5-1.5-5.5-1.5-9 .5-3.5-2-6.5-2-9-.5z"/><path d="M12 6v13.5"/><path d="M16.5 8.5v5.2"/><circle cx="15.3" cy="13.9" r="1.3" fill="currentColor"/><path d="M16.5 8.5l2 .8"/>`,
  cap: `<path d="M2 9.5L12 5l10 4.5-10 4.5z"/><path d="M6 11.3V16c0 1.4 2.7 3 6 3s6-1.6 6-3v-4.7"/><path d="M21 10v5"/>`,
  piano: `<rect x="2.5" y="5" width="19" height="14" rx="1.5"/><path d="M7.25 19v-5M12 19v-5M16.75 19v-5"/><rect x="5.6" y="5" width="2.6" height="9" rx=".5" fill="currentColor"/><rect x="10.7" y="5" width="2.6" height="9" rx=".5" fill="currentColor"/><rect x="15.8" y="5" width="2.6" height="9" rx=".5" fill="currentColor"/>`,
  check: `<path d="M5 12.5l4.5 4.5L19 7.5"/>`,
  palette: `<path d="M12 3a9 9 0 1 0 0 18c1.2 0 1.8-.8 1.8-1.7 0-1.3-1.2-1.6-1.2-2.8 0-1 .8-1.7 1.9-1.7H17a4 4 0 0 0 4-4C21 6.6 17 3 12 3z"/><circle cx="7.5" cy="11" r="1.2" fill="currentColor"/><circle cx="10" cy="7" r="1.2" fill="currentColor"/><circle cx="15" cy="7.5" r="1.2" fill="currentColor"/>`,
  disk: `<ellipse cx="12" cy="6" rx="8" ry="3"/><path d="M4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6"/><path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>`,
  memory: `<path d="M9 4a3 3 0 0 0-3 3 3 3 0 0 0-2 5 3 3 0 0 0 2 5 3 3 0 0 0 6 1V5a2 2 0 0 0-3-1zM15 4a3 3 0 0 1 3 3 3 3 0 0 1 2 5 3 3 0 0 1-2 5 3 3 0 0 1-6 1"/><path d="M12 9h2.5M12 13.5h3.5" opacity=".6"/>`,
  arrow: `<path d="M5 12h14M13 6l6 6-6 6"/>`,
};

// Variante angular (temas de esquinas rectas): mismos conceptos, líneas rectas y facetas en vez de curvas.
// Solo se sustituyen los iconos que llevan curvas; el resto ya es recto y sirve tal cual.
const ANG = {
  logo: `<path d="M12 2.5l8.2 4.75v9.5L12 21.5l-8.2-4.75v-9.5z"/><path d="M4 12l2.6-4 2.6 8 2.6-8 2.6 8 2.6-8 1.6 4"/>`,
  percusion: `<path d="M12 3.5l8 2.3v2L12 10 4 7.8v-2z"/><path d="M4 7.8v8.4l8 2.3 8-2.3V7.8"/><path d="M4 12l3 1.8M20 12l-3 1.8M9.5 15.5l2.5-2 2.5 2"/><path d="M15 3l4-1.5M9 3L5 1.5"/>`,
  armonia: `<rect x="3" y="4" width="18" height="16" rx="0"/><path d="M8 4v10M12 4v10M16 4v10"/><path d="M8 14v6M12 14v6M16 14v6" opacity=".45"/>`,
  melodia: `<path d="M9 18V5l11-2v12"/><path d="M4 16h5v4H4zM15 13h5v4h-5z"/><path d="M9 9l11-2"/>`,
  settings: `<path d="M12 8.5l3.5 1.5 1.5 3.5-1.5 3.5L12 18.5 8.5 17 7 13.5 8.5 10z"/><path d="M12 2v3.5M12 18.5V22M4.9 4.9l2.4 2.4M16.7 16.7l2.4 2.4M2 12h3.5M18.5 12H22M4.9 19.1l2.4-2.4M16.7 7.3l2.4-2.4"/>`,
  folder: `<path d="M3 5h6l2 2.5h10V20H3z"/>`,
  search: `<path d="M5 5h11v11H5z"/><path d="M16 16l4.5 4.5"/>`,
  cloud: `<path d="M5 18l-1.5-5 4-3.5 3-4.5 5 2 2.5 4.5 3 1.5-1.5 5z"/><path d="M12 15.5v-5M9.8 12.6L12 10.4l2.2 2.2"/>`,
  speaker: `<path d="M5 2.5h14v19H5z"/><path d="M12 11l3.5 3.5-3.5 3.5-3.5-3.5z"/><path d="M10.7 7h2.6"/>`,
  maestro: `<path d="M9 3.5l3.5 3.5L9 10.5 5.5 7z"/><path d="M2.5 21l1.5-6.5h8.5"/><path d="M14 13l7.5-7.5"/><circle cx="14" cy="13" r="1.2" fill="currentColor"/><path d="M17 17.5l1 1 3-3"/>`,
  memory: `<path d="M12 4l-6 1.5-2 5 2 5 6 3.5zM12 4l6 1.5 2 5-2 5-6 3.5"/><path d="M12 9h2.5M12 13.5h3.5" opacity=".45"/>`,
};

export function icon(name, size = 18, cls = "") {
  const d = (document.documentElement.dataset.shape === "angular" && ANG[name]) || P[name] || P.fx;
  return `<svg class="ico ${cls}" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
}

// Rellena todos los elementos <i data-icon="nombre"> del HTML
export function hydrateIcons(root = document) {
  root.querySelectorAll("[data-icon]").forEach((el) => {
    el.innerHTML = icon(el.dataset.icon, parseInt(el.dataset.size || "18"));
  });
}
