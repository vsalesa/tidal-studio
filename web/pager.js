// Listas largas sin scroll: se reparten en páginas que caben en la ventana (‹ 2 / 7 ›).
// Cada entrada es [contenedor, elementos]; el contenedor ocupa el alto que le sobra a su ventana.
const TARGETS = [
  [".lb-list", ".lb-row"],
  [".sm-list", ":scope > *"],
  [".il-grid", ".il-card"],
  [".mem-styles", ":scope > .mem-style"],
  [".mem-cases", ":scope > .mem-case"],
  [".il-cats", ":scope > .il-cat"],
  [".sk-grid", ".sk-card"],
  [".cs-list", ":scope > button"],
  ["#hist-list", ":scope > li"],
  ["#catalog", ":scope > *"],
  ["#palette .pal-group.cur", ":scope > .pal-block"],
  ["#tracks", ":scope > *"],
  ["#chips", ":scope > button"],
  ["#concepts", ":scope > *"],
  ["#idea-list", ":scope > *"],
  ["#theme-grid", ".theme-card"],
  ["#ag-roles", ":scope > *"],
];
let busy = false, queued = false;

function barOf(c) {
  let bar = c.nextElementSibling;
  if (!bar || !bar.classList.contains("pg-bar")) {
    bar = document.createElement("div"); bar.className = "pg-bar";
    bar.innerHTML = `<button type="button" data-pg="-1" aria-label="‹">‹</button><span></span><button type="button" data-pg="1" aria-label="›">›</button>`;
    bar.addEventListener("click", (e) => { const b = e.target.closest("[data-pg]"); if (b) go(c, c._pg.p + +b.dataset.pg); });
    c.after(bar);
    c.addEventListener("wheel", (e) => { if (c._pg && c._pg.pages.length > 1 && Math.abs(e.deltaY) > 8) { e.preventDefault(); go(c, c._pg.p + (e.deltaY > 0 ? 1 : -1)); } }, { passive: false });
  }
  return bar;
}

function go(c, p) {
  const g = c._pg; if (!g) return;
  p = Math.max(0, Math.min(g.pages.length - 1, p)); g.p = p;
  g.items.forEach((it, i) => { it.style.display = i >= g.pages[p][0] && i < g.pages[p][1] ? "" : "none"; });
  const bar = barOf(c); const n = g.pages.length;
  bar.style.visibility = n > 1 ? "visible" : "hidden";
  bar.querySelector("span").textContent = `${p + 1} / ${n}`;
  bar.querySelector("[data-pg='-1']").disabled = p === 0;
  bar.querySelector("[data-pg='1']").disabled = p === n - 1;
}

function layout(c, itemSel) {
  const items = [...c.querySelectorAll(itemSel)];
  c.classList.add("pgd"); barOf(c);
  if (!c.clientHeight || !items.length) { c._pg = null; items.forEach((i) => { i.style.display = ""; }); const b = c.nextElementSibling; if (b && b.classList.contains("pg-bar")) b.style.visibility = "hidden"; return; }
  items.forEach((i) => { i.style.display = ""; });
  const head = items[0].offsetTop, avail = c.clientHeight - head, pages = []; let start = 0, top0 = head;
  items.forEach((it, i) => {
    if (it.offsetTop + it.offsetHeight - top0 > avail && i > start) { pages.push([start, i]); start = i; top0 = it.offsetTop; }
  });
  pages.push([start, items.length]);
  // un elemento más alto que la página no se corta: esa página tendrá su propio scroll
  c.dataset.tall = pages.some(([a, z]) => z - a === 1 && items[a].offsetHeight > avail + 2) ? "1" : "";
  const old = c._pg;
  c._pg = { items, pages, p: old ? Math.min(old.p, pages.length - 1) : 0 };
  go(c, c._pg.p);
}

function run() {
  queued = false; busy = true;
  for (const [cs, is] of TARGETS) document.querySelectorAll(cs).forEach((c) => layout(c, is));
  busy = false; obs.takeRecords();
}
function schedule() { if (busy || queued) return; queued = true; requestAnimationFrame(run); }

const obs = new MutationObserver(schedule);
export function resetPage(c) { if (c) c._pg = null; }
export function initPager() {
  obs.observe(document.body, { childList: true, subtree: true });
  window.addEventListener("resize", schedule);
  // al abrir una ventana su contenido ya está pintado pero sin medir
  document.addEventListener("toggle", schedule, true);
  new MutationObserver(schedule).observe(document.body, { attributes: true, attributeFilter: ["open", "hidden"], subtree: true });
}
