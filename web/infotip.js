// Botón ⓘ de información: las casillas llevan un texto corto y la explicación larga va aquí.
// info("explicación", "explanation") devuelve el HTML del botón; en index.html se escribe a mano:
//   <button type="button" class="info-i" data-info="…" data-info-en="…">i</button>
// Un solo globo para toda la app: se abre al pasar el ratón, al enfocar o al pulsar; se cierra con Esc, al salir o al hacer scroll.
import { L } from "./i18n.js";
import { esc } from "./safe.js";

export const info = (es, en) =>
  `<button type="button" class="info-i" aria-label="${esc(L("Más información", "More info"))}" data-info="${esc(es)}"${en ? ` data-info-en="${esc(en)}"` : ""}>i</button>`;

let pop = null, owner = null, pinned = false;
const text = (b) => (L(false, true) && b.dataset.infoEn) || b.dataset.info || "";

function show(b) {
  if (!pop) {
    pop = document.createElement("div");
    pop.className = "info-pop"; pop.id = "info-pop"; pop.setAttribute("role", "tooltip");
  }
  // Dentro de un <dialog> modal el globo tiene que vivir en el diálogo para quedar por encima
  const dlg = b.closest("dialog[open]");
  const host = dlg && dlg.matches(":modal") ? dlg : document.body;
  if (pop.parentNode !== host) host.appendChild(pop);
  owner = b; pop.textContent = text(b); pop.hidden = false;
  b.setAttribute("aria-describedby", "info-pop");
  const r = b.getBoundingClientRect(), w = Math.min(300, innerWidth - 16);
  pop.style.maxWidth = w + "px";
  const pw = pop.offsetWidth, ph = pop.offsetHeight;
  const left = Math.max(8, Math.min(r.left + r.width / 2 - pw / 2, innerWidth - pw - 8));
  const below = r.bottom + 6 + ph <= innerHeight - 8;
  pop.style.left = left + "px";
  pop.style.top = (below ? r.bottom + 6 : Math.max(8, r.top - ph - 6)) + "px";
}
function hide() {
  if (pop) pop.hidden = true;
  if (owner) owner.removeAttribute("aria-describedby");
  owner = null; pinned = false;
}

export function initInfoTips() {
  document.querySelectorAll(".info-i").forEach((b) => b.setAttribute("aria-label", L("Más información", "More info")));
  document.addEventListener("click", (e) => {
    const b = e.target.closest?.(".info-i");
    if (!b) { if (pinned && !e.target.closest?.(".info-pop")) hide(); return; }
    e.preventDefault();               // que no marque la casilla de su etiqueta
    if (owner === b && pinned) return hide();
    show(b); pinned = true;
  });
  document.addEventListener("mouseover", (e) => {
    const b = e.target.closest?.(".info-i");
    if (b && !pinned) show(b);
  });
  document.addEventListener("mouseout", (e) => {
    const b = e.target.closest?.(".info-i");
    if (b && !pinned && !b.contains(e.relatedTarget)) hide();
  });
  document.addEventListener("focusin", (e) => { if (e.target.matches?.(".info-i")) show(e.target); });
  document.addEventListener("focusout", (e) => { if (e.target.matches?.(".info-i") && !pinned) hide(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && owner) hide(); });
  addEventListener("scroll", () => owner && hide(), true);
  addEventListener("resize", () => owner && hide());
}
