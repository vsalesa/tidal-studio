import DOMPurify from "./vendor/purify.es.mjs";

// Etapa 3 del validador de Maestro (0.35): formato seguro.
// El texto de la IA puede traer Markdown (negrita, cursiva, listas, `código`, enlaces): se convierte a HTML con una
// LISTA BLANCA estricta de etiquetas y atributos; todo lo demás se quita. Las plantillas de la interfaz que mezclan datos
// del servidor/IA pasan por el mismo saneador (sanitizeHTML) antes de tocar el DOM, así nada ejecutable llega a la página.

export const esc = (s) => String(s ?? "")
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");

// Contadores para el Monitor (etapa 3): cuánto se ha convertido y cuánto se ha quitado
export const SAFE_STATS = { rendered: 0, tags: 0, attrs: 0, links: 0, last: [] };
const note = (kind, what) => { SAFE_STATS[kind]++; if (SAFE_STATS.last.length < 8) SAFE_STATS.last.push(`${kind}: ${what}`); };

const TEXT_TAGS = new Set(["p", "br", "strong", "b", "em", "i", "code", "pre", "ul", "ol", "li", "a", "blockquote", "span"]);
const UI_TAGS = new Set([...TEXT_TAGS, "div", "button", "label", "input", "select", "option", "optgroup", "textarea", "small", "sub", "sup", "table", "thead", "tbody", "tr", "td", "th",
  "h1", "h2", "h3", "h4", "h5", "details", "summary", "hr", "output", "audio", "svg", "g", "path", "circle", "rect", "line", "polyline", "polygon", "ellipse", "text", "defs", "title", "use", "kbd", "mark", "del", "ins", "img"]);
const BASE_ATTRS = new Set(["class", "title", "role", "colspan", "rowspan"]);
const UI_ATTRS = new Set(["type", "value", "min", "max", "step", "checked", "disabled", "selected", "placeholder", "name", "for", "open", "readonly", "maxlength", "rows", "cols", "spellcheck", "tabindex",
  "viewbox", "preserveaspectratio", "d", "fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "cx", "cy", "r", "rx", "ry", "x", "y", "x1", "x2", "y1", "y2", "width", "height", "points", "transform", "opacity", "xmlns", "preload", "controls", "src", "alt", "text-anchor", "font-size", "id"]);
const SAFE_URI = /^(?:https?:|mailto:|#|\/(?!\/)|blob:|[\w./-]+$)/i;   // sin javascript:, data:, vbscript: ni //host
const BAD_STYLE = /url\s*\(|expression|javascript|@import|behavior|binding|\\/i;

// El saneador es DOMPurify (vendor/, Apache-2.0 o MPL-2.0) con NUESTRA lista blanca de etiquetas y atributos.
// mode "text": solo formato de texto (lo que escribe la IA). mode "ui": plantillas de la app (botones, formularios, iconos SVG).
let hooked = false;
function hookOnce() {
  if (hooked) return;
  hooked = true;
  DOMPurify.addHook("uponSanitizeAttribute", (node, data) => {
    if (data.attrName === "style" && BAD_STYLE.test(data.attrValue)) data.keepAttr = false;   // estilos en línea sin url(), expression ni @import
  });
  DOMPurify.addHook("afterSanitizeAttributes", (node) => {
    if (node.tagName === "A") {
      node.setAttribute("rel", "noopener noreferrer");
      const h = node.getAttribute("href") || "";
      if (h && !h.startsWith("#")) node.setAttribute("target", "_blank");
    }
  });
}

export function sanitizeHTML(html, mode = "ui") {
  hookOnce();
  const text = mode === "text";
  const out = DOMPurify.sanitize(String(html ?? ""), {
    ALLOWED_TAGS: [...(text ? TEXT_TAGS : UI_TAGS)],
    ALLOWED_ATTR: [...BASE_ATTRS, ...(text ? ["href"] : [...UI_ATTRS, "href", "style"])],
    ALLOW_DATA_ATTR: true,
    ALLOW_ARIA_ATTR: true,
    ALLOWED_URI_REGEXP: SAFE_URI,
    FORBID_ATTR: text ? ["style"] : [],
  });
  SAFE_STATS.rendered++;
  for (const r of DOMPurify.removed || []) {   // contadores del Monitor
    if (r.element && r.element.nodeName !== "BODY") note("tags", (r.element.nodeName || "?").toLowerCase());
    else if (r.attribute) note(/^(href|src|xlink:href)$/i.test(r.attribute.name) ? "links" : "attrs", r.attribute.name);
  }
  return out;
}

// ---- Markdown mínimo → HTML. Primero se escapa TODO; las etiquetas las crea este código, no la IA.
function inline(s) {
  const codes = [];
  let t = esc(s).replace(/`([^`\n]+)`/g, (_, c) => { codes.push(c); return `\u0000${codes.length - 1}\u0000`; });
  t = t.replace(/\[([^\]\n]+)\]\((https?:\/\/[^\s)]+)\)/g, (_, label, url) => `<a href="${url}">${label}</a>`)
    .replace(/\*\*([^*\n]+)\*\*|__([^_\n]+)__/g, (_, a, b) => `<strong>${a ?? b}</strong>`)
    .replace(/(^|[\s(])\*([^*\n]+)\*(?=$|[\s).,;:!?])/g, "$1<em>$2</em>")
    .replace(/(^|[\s(])_([^_\n]+)_(?=$|[\s).,;:!?])/g, "$1<em>$2</em>");
  return t.replace(/\u0000(\d+)\u0000/g, (_, i) => `<code>${codes[+i]}</code>`);
}

export function mdToHTML(text) {
  const lines = String(text ?? "").replace(/\r\n?/g, "\n").split("\n");
  const out = [];
  let list = null, para = [], code = null;
  const flushP = () => { if (para.length) { out.push(`<p>${para.map(inline).join("<br>")}</p>`); para = []; } };
  const flushL = () => { if (list) { out.push(`<${list.tag}>${list.items.map((i) => `<li>${inline(i)}</li>`).join("")}</${list.tag}>`); list = null; } };
  for (const line of lines) {
    if (/^\s*```/.test(line)) {
      if (code) { out.push(`<pre><code>${esc(code.join("\n"))}</code></pre>`); code = null; } else { flushP(); flushL(); code = []; }
      continue;
    }
    if (code) { code.push(line); continue; }
    const ul = line.match(/^\s*[-*•]\s+(.*)$/), ol = line.match(/^\s*\d+[.)]\s+(.*)$/);
    if (ul || ol) {
      flushP();
      const tag = ul ? "ul" : "ol";
      if (!list || list.tag !== tag) { flushL(); list = { tag, items: [] }; }
      list.items.push((ul || ol)[1]);
    } else if (!line.trim()) { flushP(); flushL(); }
    else { flushL(); para.push(line); }
  }
  if (code) out.push(`<pre><code>${esc(code.join("\n"))}</code></pre>`);
  flushP(); flushL();
  return out.join("");
}

// Texto de la IA → HTML seguro (formato conservado). Si hay un fallo, texto plano escapado.
export function md(text) {
  try { return sanitizeHTML(mdToHTML(text), "text"); } catch { return esc(text); }
}
// Plantilla de la interfaz (con datos del servidor) → HTML saneado
export const safe = (html) => sanitizeHTML(html, "ui");
