// Ajustes con pestañas laterales, 2 columnas y buscador. Solo cambia el contenedor: los paneles
// (#lmod-settings, #cap-settings…) se pintan igual que antes.
const KEY = "ts-settings-tab";
const q1 = (s, r = document) => r.querySelector(s);
const qa = (s, r = document) => [...r.querySelectorAll(s)];

export function showSettingsTab(tab) {
  const dlg = q1("#settings"); if (!dlg) return;
  if (!qa(".set-pane", dlg).some((p) => p.dataset.pane === tab)) tab = "ai";
  qa(".set-pane", dlg).forEach((p) => { p.hidden = p.dataset.pane !== tab; });
  qa("#set-tabs [data-tab]", dlg).forEach((b) => { const on = b.dataset.tab === tab; b.classList.toggle("on", on); b.setAttribute("aria-selected", on); });
  try { localStorage.setItem(KEY, tab); } catch {}
  const pane = q1(`.set-pane[data-pane="${tab}"]`, dlg); if (pane) pane.scrollTop = 0;
}

// Abre Ajustes en la pestaña que contiene el elemento (p. ej. #gh-section → Datos)
export function showSettingsFor(el) {
  const pane = el && el.closest && el.closest(".set-pane");
  if (pane) { clearSearch(); showSettingsTab(pane.dataset.pane); }
}

function clearSearch() { const s = q1("#set-search"); if (s && s.value) { s.value = ""; applySearch(); } }

function applySearch() {
  const dlg = q1("#settings"); const q = (q1("#set-search").value || "").trim().toLowerCase();
  const hits = new Set();
  qa(".set-card", dlg).forEach((c) => {
    const text = (c.textContent + " " + qa("input,select", c).map((i) => i.placeholder || "").join(" ")).toLowerCase();
    const hit = !q || text.includes(q);
    c.hidden = !hit;
    if (hit && q) hits.add(c.closest(".set-pane").dataset.pane);
  });
  qa("#set-tabs [data-tab]", dlg).forEach((b) => b.classList.toggle("dim", !!q && !hits.has(b.dataset.tab)));
  q1("#set-empty").hidden = !q || hits.size > 0;
  if (q && hits.size) {
    const cur = q1("#set-tabs .on") && q1("#set-tabs .on").dataset.tab;
    if (!hits.has(cur)) showSettingsTab([...hits][0]);
  }
}

export function initSettingsTabs() {
  const dlg = q1("#settings"); if (!dlg) return;
  q1("#set-tabs").addEventListener("click", (e) => { const b = e.target.closest("[data-tab]"); if (b) showSettingsTab(b.dataset.tab); });
  q1("#set-tabs").addEventListener("keydown", (e) => {
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    const bs = qa("#set-tabs [data-tab]"); const i = bs.indexOf(document.activeElement); if (i < 0) return;
    e.preventDefault(); const n = bs[(i + (e.key === "ArrowDown" ? 1 : bs.length - 1)) % bs.length]; n.focus(); showSettingsTab(n.dataset.tab);
  });
  q1("#set-search").addEventListener("input", applySearch);
  q1("#set-search").addEventListener("keydown", (e) => { if (e.key === "Enter") e.preventDefault(); });
  dlg.addEventListener("close", clearSearch);
  let last = "ai"; try { last = localStorage.getItem(KEY) || "ai"; } catch {}
  showSettingsTab(last);
}
