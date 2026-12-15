// Dónde se guarda y cómo se llama (0.34.7): la carpeta de canciones en tu ordenador, el repositorio / rama / carpeta de
// GitHub y el nombre de la canción actual (también en GitHub, aunque ya esté subida). Cada sitio se enseña con su estado.
import { info } from "./infotip.js";
import { L } from "./i18n.js";
import { icon } from "./icons.js";

const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const two = (s) => { const [es, en] = String(s || "").split("|"); return L(es, en || es); };
let ctx = null, dlg = null, busy = "", note = null;

export function initLocations(c) {
  ctx = c;
  dlg = document.querySelector("#locations");
  dlg.querySelector("[data-close]").onclick = () => dlg.close();
  dlg.querySelector("#loc-body").addEventListener("click", onClick);
}

const slugOf = (n) => ctx.slugify(n);
const chip = (ok, text) => `<span class="pill ${ok ? "ok" : "warn"}">${icon(ok ? "check" : "explain", 14)}<span>${esc(text)}</span></span>`;
const path = (...parts) => `<code class="loc-path">${parts.map(esc).join('<span class="loc-sep">/</span>')}</code>`;

export async function openLocations() {
  if (!dlg.open) dlg.showModal();
  note = null;
  await render();
}

async function render() {
  const body = dlg.querySelector("#loc-body");
  body.innerHTML = `<p class="hint">${L("Mirando dónde está todo…", "Checking where everything is…")}</p>`;
  let local = null, cfg = null;
  try { local = (await ctx.api("/api/songs/local")).status; cfg = await ctx.api("/api/config"); } catch { /* sin servidor */ }
  const st = ctx.getState(), gh = st.github && st.github.slug ? st.github : null;
  const g = (cfg && cfg.github) || {}, where = ctx.server().ghWhere || { repo: g.repo, branch: g.branch, folder: g.folder };
  const ready = !!ctx.server().github;
  const slug = gh ? gh.slug : slugOf(st.name || "");
  const here = gh && gh.repo && where.repo && `${gh.repo}|${gh.path}` === `${where.repo}|${where.folder}/${gh.slug}`;
  const nameMismatch = gh && st.name && slugOf(st.name) !== gh.slug;
  body.innerHTML = `
    ${note ? `<p class="loc-note ${note.err ? "err" : "ok"}">${esc(note.text)}</p>` : ""}
    <section class="loc-card">
      <h3>${icon("melodia", 16)} ${L("Esta canción", "This song")}</h3>
      <label>${L("Nombre", "Name")} <input id="loc-name" value="${esc(st.name || "")}" placeholder="${esc(L("Mi canción", "My song"))}"></label>
      <div class="loc-flow">
        <div class="loc-node"><b>${L("En este ordenador", "On this computer")}</b>
          ${local ? path(local.dir, slugOf(st.name || ""))  : "—"}
          ${local ? chip(local.writable, local.writable ? L("se puede escribir", "writable") : L("no se puede escribir", "not writable")) : ""}</div>
        <div class="loc-arrow">${icon("cloud", 18)}</div>
        <div class="loc-node"><b>GitHub</b>
          ${gh ? path(gh.repo || where.repo || "", gh.path || `${where.folder}/${gh.slug}`) : (ready ? path(where.repo || "", where.folder || "songs", slug) : "—")}
          ${gh ? (here || !where.repo ? chip(true, L("en el sitio de Ajustes", "at the Settings location")) : chip(false, L("en otro sitio que Ajustes", "somewhere other than Settings")))
            : chip(false, ready ? L("aún no subida", "not uploaded yet") : L("GitHub sin configurar", "GitHub not set up"))}</div>
      </div>
      ${nameMismatch ? `<p class="hint">${L(`La carpeta en GitHub sigue llamándose «${gh.slug}», aunque la canción ya se llame de otra forma.`, `The folder on GitHub is still called «${gh.slug}», even though the song has a different name now.`)}</p>` : ""}
      <div class="row">
        <button class="primary" data-a="rename" ${busy ? "disabled" : ""}>${icon("sliders", 14)} ${gh ? L("Renombrar aquí y en GitHub", "Rename here and on GitHub") : L("Renombrar", "Rename")}</button>
        ${gh && !here && where.repo ? `<button data-a="move" ${busy ? "disabled" : ""}>${icon("cloud", 14)} ${L("Mover a la ubicación de Ajustes", "Move to the Settings location")}</button>` : ""}
      </div>
      <p class="hint">${gh ? L("En GitHub se mueve la carpeta en un solo commit (el historial se conserva) y no se pisa ninguna otra canción: si el nombre ya existe, te lo digo.", "On GitHub the folder moves in a single commit (history is kept) and no other song is overwritten: if the name already exists, I'll tell you.")
        : L("Esta canción aún no está en GitHub: solo se renombra la carpeta de tu ordenador.", "This song isn't on GitHub yet: only the folder on your computer is renamed.")}</p>
      ${busy ? `<p class="hint">${esc(busy)}</p>` : ""}
    </section>
    <section class="loc-card">
      <h3>${icon("cloud", 16)} ${L("Dónde guarda GitHub", "Where GitHub saves")}</h3>
      <div class="loc-three">
        <label>${L("Repositorio", "Repository")} <input id="loc-repo" value="${esc(g.repo || "")}" placeholder="usuario/mis-canciones"></label>
        <label>${L("Rama", "Branch")} <input id="loc-branch" value="${esc(g.branch || "main")}"></label>
        <label>${L("Carpeta", "Folder")} <input id="loc-folder" value="${esc(g.folder || "songs")}"></label>
      </div>
      <div class="row"><button data-a="gh-save" ${busy ? "disabled" : ""}>${icon("save", 14)} ${L("Cambiar y probar", "Change and test")}</button>
        ${chip(ready, ready ? L("GitHub listo", "GitHub ready") : L("falta el token o el repositorio (Ajustes)", "token or repository missing (Settings)"))}</div>
      <p class="hint">${L("Las canciones nuevas y cada guardado van a este sitio. Las que ya están en otro sitio no se mueven solas: ábrelas y pulsa «Mover a la ubicación de Ajustes».", "New songs and every save go to this place. Songs that are already somewhere else don't move by themselves: open them and press «Move to the Settings location».")}</p>
    </section>
    <section class="loc-card">
      <h3>${icon("folder", 16)} ${L("Carpeta en tu ordenador", "Folder on your computer")}</h3>
      ${local ? `<div class="loc-node">${path(local.dir)} ${chip(local.writable, L(`${local.songs} canciones`, `${local.songs} songs`))}
        ${local.custom ? "" : `<span class="hint">${L("(la de siempre)", "(the default)")}</span>`}</div>` : ""}
      <label>${L("Nueva carpeta (ruta completa)", "New folder (full path)")} <input id="loc-dir" value="${esc(local && local.custom ? local.dir : "")}" placeholder="${esc(local ? local.default : "")}"></label>
      <div class="check-row"><label class="check"><input type="checkbox" id="loc-move" checked> <span>${L("Mover mis canciones", "Move my songs")}</span></label>${info("Lleva las canciones que ya tienes a la carpeta nueva. Si lo desmarcas, se quedan donde están.", "Moves the songs you already have to the new folder. If unticked, they stay where they are.")}</div>
      <div class="row"><button data-a="dir" ${busy ? "disabled" : ""}>${icon("folder", 14)} ${L("Cambiar carpeta", "Change folder")}</button>
        ${local && local.custom ? `<button data-a="dir-default" ${busy ? "disabled" : ""}>${L("Volver a la de siempre", "Back to the default")}</button>` : ""}</div>
      <p class="hint">${L("Si en la carpeta nueva ya hay una canción con el mismo nombre, no se pisa: se queda donde estaba y te lo aviso.", "If the new folder already has a song with the same name it is not overwritten: it stays where it was and I tell you.")}</p>
    </section>`;
}

// Renombra la canción abierta (también la carpeta en GitHub si ya está subida). Lo usan este diálogo y la pestaña (doble clic).
export async function renameSong(raw) {
  const name = cleanName(raw), st = ctx.getState();
  if (!name) throw new Error("Escribe un nombre.|Type a name.");
  const gh = st.github && st.github.slug ? st.github : null;
  let extra = "";
  if (gh && slugOf(name) !== gh.slug) {
    const w = ctx.server().ghWhere || {};
    const r = await ctx.api("/api/github/relocate", { src: { repo: gh.repo, branch: w.branch, folder: gh.path.split("/").slice(0, -1).join("/") || w.folder, slug: gh.slug },
      slug: slugOf(name), project: { ...ctx.projectPayload(), name } });
    st.github = ctx.ghFrom(r);
    extra = ` GitHub: ${r.remote}.`;
  }
  st.name = name; document.querySelector("#proj-name").value = name;
  ctx.save();
  return L(`Renombrada a «${name}».`, `Renamed to «${name}».`) + extra;
}

const val = (id) => dlg.querySelector(id).value.trim();
// El nombre acaba en plantillas HTML de toda la app: se quitan los caracteres de marcado desde el origen
const cleanName = (v) => String(v).replace(/[<>&"'`]/g, "").trim().slice(0, 120);
async function run(msg, fn) {
  busy = msg; await render();
  try { note = { text: await fn() }; } catch (e) { note = { err: true, text: two(e.message) }; }
  busy = ""; await render();
}

async function onClick(e) {
  const b = e.target.closest("button[data-a]");
  if (!b || busy) return;
  const st = ctx.getState(), a = b.dataset.a;
  if (a === "rename") {
    const name = cleanName(val("#loc-name"));
    if (!name) { note = { err: true, text: L("Escribe un nombre.", "Type a name.") }; return render(); }
    return run(L("Renombrando…", "Renaming…"), () => renameSong(name));
  }
  if (a === "move") {
    return run(L("Moviendo en GitHub…", "Moving on GitHub…"), async () => {
      const gh = st.github, w = ctx.server().ghWhere || {};
      const r = await ctx.api("/api/github/relocate", { src: { repo: gh.repo, branch: w.branch, folder: gh.path.split("/").slice(0, -1).join("/"), slug: gh.slug },
        slug: gh.slug, project: ctx.projectPayload() });
      st.github = ctx.ghFrom(r); ctx.save();
      return L(`Movida a ${r.remote}.`, `Moved to ${r.remote}.`);
    });
  }
  if (a === "gh-save") {
    return run(L("Probando GitHub…", "Testing GitHub…"), async () => {
      await ctx.api("/api/config", { github: { repo: val("#loc-repo"), branch: val("#loc-branch") || "main", folder: val("#loc-folder") || "songs" } });
      await ctx.refreshStatus();
      const t = await ctx.api("/api/github/test", {});
      if (!t.repo_exists) throw new Error(`No encuentro ${t.repo || "el repositorio"}: ¿existe y el token tiene acceso?|Cannot find ${t.repo || "the repository"}: does it exist and can the token reach it?`);
      return L(`Listo: se guardará en ${t.repo} (${t.private ? "privado" : "público"}).`, `Done: songs will be saved in ${t.repo} (${t.private ? "private" : "public"}).`);
    });
  }
  if (a === "dir" || a === "dir-default") {
    return run(L("Cambiando carpeta…", "Changing folder…"), async () => {
      const r = await ctx.api("/api/songs/folder", { dir: a === "dir" ? val("#loc-dir") : "", move: dlg.querySelector("#loc-move").checked });
      const sk = (r.skipped || []).length ? L(` No he pisado ${r.skipped.length} que ya existían allí: ${r.skipped.join(", ")}.`, ` I did not overwrite ${r.skipped.length} that already existed there: ${r.skipped.join(", ")}.`) : "";
      return L(`Ahora las canciones van a ${r.dir}. Movidas: ${r.moved.length}.`, `Songs now go to ${r.dir}. Moved: ${r.moved.length}.`) + sk;
    });
  }
}
