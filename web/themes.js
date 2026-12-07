// Temas (0.35): cambian SOLO colores, tipografías, radios y sombras (variables de style.css).
// Un tema = un archivo web/themes/<id>.css generado por tools/gen_themes.py; la lista está en themes/index.json.
// El de serie, «Partitura», no tiene archivo: son los valores de :root.
import { L } from "./i18n.js";
import { hydrateIcons } from "./icons.js";

const KEY = "tidal-studio-theme";
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const PARTITURA = { id: "partitura", name: "Partitura", dark: false, group: "featured", swatch: ["#f6f1e7", "#fffdf8", "#1f1c17", "#d9482b"], radius: 12, pill: "99px", contrast: 15 };
let list = [PARTITURA];

const STAFF = "tidal-studio-staff";
export const currentStaff = () => { try { return localStorage.getItem(STAFF) || "auto"; } catch { return "auto"; } };
export function applyStaff(v) {
  if (!["auto", "on", "off"].includes(v)) v = "auto";
  try { v === "auto" ? localStorage.removeItem(STAFF) : localStorage.setItem(STAFF, v); } catch {}
  if (v === "auto") delete document.documentElement.dataset.staff; else document.documentElement.dataset.staff = v;
  return v;
}

export const currentTheme = () => { try { return localStorage.getItem(KEY) || "partitura"; } catch { return "partitura"; } };

export function applyTheme(id) {
  if (!/^[a-z0-9-]+$/.test(id || "")) id = "partitura";
  const t = list.find((x) => x.id === id) || PARTITURA;
  const root = document.documentElement; root.classList.add("theme-switching"); setTimeout(() => root.classList.remove("theme-switching"), 600);
  const shape = t.shape === "angular" ? "angular" : "";
  const de = document.documentElement, prev = de.dataset.shape || "";
  try {
    if (id === "partitura") { localStorage.removeItem(KEY); localStorage.removeItem(KEY + "-shape"); }
    else { localStorage.setItem(KEY, id); localStorage.setItem(KEY + "-shape", shape); }
  } catch {}
  let link = document.getElementById("theme-css");
  if (id === "partitura") { link?.remove(); delete de.dataset.theme; delete de.dataset.shape; }
  else {
    de.dataset.theme = id; de.dataset.shape = shape;
  }
  if (prev !== (de.dataset.shape || "")) hydrateIcons(document);   // cambia el juego de iconos (curvo ↔ angular)
  if (id === "partitura") return id;
  if (!link) { link = document.createElement("link"); link.rel = "stylesheet"; link.id = "theme-css"; document.head.appendChild(link); }
  link.href = `themes/${id}.css`;
  return id;
}

async function load() {
  try {
    const r = await fetch("themes/index.json", { cache: "no-cache" });
    const j = await r.json();
    list = (j.themes || []).some((t) => t.id === "partitura") ? j.themes : [PARTITURA, ...(j.themes || [])];
    if (!list.some((t) => t.id === currentTheme())) applyTheme("partitura");   // un tema guardado que ya no existe
  } catch { list = [PARTITURA]; }
}

// Pestaña «Aspecto» de Ajustes: rejilla de tarjetas con filtro claro/oscuro y búsqueda.
export async function renderThemes(el) {
  await load();
  let cur = currentTheme(), mode = "all", q = "";
  const card = (t) => `<button type="button" class="theme-card ${t.id === cur ? "on" : ""}" data-theme-id="${esc(t.id)}" aria-pressed="${t.id === cur}">
      <span class="theme-prev" style="background:${t.swatch[0]};border-color:${t.swatch[2]}33">
        <span class="theme-prev-card" style="background:${t.swatch[1]};color:${t.swatch[2]};border-radius:${Math.min(t.radius, 14)}px"><i style="background:${t.swatch[3]};border-radius:${t.pill || "50%"}"></i><b>Aa</b></span>
      </span>
      <span class="theme-name">${esc(t.name)}</span>
      <small>${t.dark ? L("Oscuro", "Dark") : L("Claro", "Light")}</small></button>`;
  const draw = () => {
    const shown = list.filter((t) => (mode === "all" || (mode === "dark") === t.dark) && (!q || t.name.toLowerCase().includes(q)));
    const feat = shown.filter((t) => t.group === "featured"), more = shown.filter((t) => t.group !== "featured");
    el.innerHTML = `<p class="hint">${L("Cambia colores, tipografías, esquinas y sombras. La estructura, la barra superior, los iconos de música y las fotos de instrumentos se quedan igual.",
      "Changes colors, fonts, corners and shadows. The layout, the top bar, the music icons and the instrument photos stay the same.")}
      <br>${L("Temas no oficiales, inspirados en esos sistemas de diseño y sin relación con las marcas que los nombran.", "Unofficial themes inspired by those design systems and not affiliated with the brands they are named after.")}</p>
      <div class="staff-row"><label>${L("Líneas de pentagrama en la cabecera", "Staff lines in the header")}
        <select id="staff-sel">${[["auto", L("Solo en Partitura", "Only in Partitura")], ["on", L("Siempre", "Always")], ["off", L("Ocultas", "Hidden")]].map(([k, n]) => `<option value="${k}" ${currentStaff() === k ? "selected" : ""}>${n}</option>`).join("")}</select></label></div>
      <div class="theme-bar">
        <div class="seg" role="group">${[["all", L("Todos", "All")], ["light", L("Claros", "Light")], ["dark", L("Oscuros", "Dark")]]
          .map(([k, n]) => `<button type="button" data-mode="${k}" class="${mode === k ? "on" : ""}">${n}</button>`).join("")}</div>
        <input type="search" id="theme-q" placeholder="${L("Buscar tema…", "Search themes…")}" value="${esc(q)}">
        <span class="hint">${shown.length} / ${list.length}</span></div>
      <div class="theme-grid" id="theme-grid">${[...feat, ...more].map(card).join("")}</div>
      ${shown.length ? "" : `<p class="hint">${L("Ningún tema coincide.", "No theme matches.")}</p>`}`;
    el.querySelectorAll("[data-theme-id]").forEach((b) => b.addEventListener("click", () => { cur = applyTheme(b.dataset.themeId); draw(); }));
    el.querySelectorAll("[data-mode]").forEach((b) => b.addEventListener("click", () => { mode = b.dataset.mode; draw(); }));
    el.querySelector("#staff-sel").addEventListener("change", (e) => applyStaff(e.target.value));
    const inp = el.querySelector("#theme-q");
    inp.addEventListener("input", () => { q = inp.value.trim().toLowerCase(); draw(); const n = el.querySelector("#theme-q"); n.focus(); n.setSelectionRange(q.length, q.length); });
  };
  draw();
}
