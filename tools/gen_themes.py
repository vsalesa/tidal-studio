#!/usr/bin/env python3
"""Genera los temas de la web (web/themes/*.css + index.json) a partir de las
design-systems/*/tokens.css de open-design (Apache-2.0, ver web/themes/NOTICE.md).

Uso:  python3 tools/gen_themes.py /ruta/a/open-design [--out web/themes]

Solo copia VALORES de diseño (colores, radios, tipografías) a las variables de style.css; cada tema
lleva el nombre de su paquete (sin logotipos) y se presenta como no oficial, sin relación con la marca. Cada tema pasa una comprobación de contraste (WCAG); si no pasa, se corrige y, si
aun así no llega, se descarta. Añadir un tema = tener su tokens.css y volver a ejecutar esto.
"""
import colorsys, json, os, re, sys, zlib

CURATED = ["apple", "raycast", "elevenlabs", "linear-app", "spotify", "cursor", "vercel", "warp", "arc",
           "supabase", "posthog", "notion", "stripe", "nvidia", "tesla", "playstation", "runwayml",
           "ollama", "x-ai", "ferrari", "minimax"]
HUES = [(15, "Crimson"), (40, "Amber"), (62, "Gold"), (95, "Lime"), (160, "Emerald"), (185, "Teal"),
        (205, "Cyan"), (225, "Azure"), (250, "Cobalt"), (275, "Indigo"), (305, "Violet"), (335, "Magenta"), (361, "Rose")]
NOUNS = ["Harbor", "Studio", "Atlas", "Ember", "Prism", "Meadow", "Quartz", "Lantern", "Orbit", "Delta", "Nova",
         "Canyon", "Summit", "Echo", "Velvet", "Aurora", "Granite", "Breeze", "Mosaic", "Cedar", "Pulse", "Tundra"]

def parse_color(s):
    s = s.strip().lower()
    m = re.fullmatch(r"#([0-9a-f]{3,8})", s)
    if m:
        h = m.group(1)
        if len(h) in (3, 4): h = "".join(c * 2 for c in h)
        if len(h) in (6, 8): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r"rgba?\(\s*(\d+)[ ,]+(\d+)[ ,]+(\d+)[^)]*\)", s)
    if m: return tuple(int(x) for x in m.groups())
    return None

def hexc(c): return "#%02x%02x%02x" % tuple(max(0, min(255, round(v))) for v in c)
def lum(c):
    f = lambda v: (v / 255 / 12.92) if v / 255 <= .03928 else (((v / 255 + .055) / 1.055) ** 2.4)
    return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2])
def ratio(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True); return (x + .05) / (y + .05)
def mix(a, b, t): return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))   # t=0 -> a, t=1 -> b

def read_tokens(path):
    txt = open(path, encoding="utf-8").read()
    txt = re.sub(r"/\*.*?\*/", "", txt, flags=re.S)
    m = re.search(r":root\s*\{(.*?)\n\}", txt, flags=re.S)
    vars_ = dict(re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", m.group(1))) if m else {}
    def res(v, d=0):
        v = v.strip()
        m2 = re.fullmatch(r"var\((--[\w-]+)(?:\s*,\s*(.*))?\)", v)
        if m2 and d < 8: return res(vars_.get(m2.group(1), m2.group(2) or ""), d + 1)
        return v
    return {k: res(v) for k, v in vars_.items()}

def px(v, default):
    m = re.fullmatch(r"([\d.]+)px", (v or "").strip())
    return float(m.group(1)) if m else default

def fix_against(c, bg, want):
    """Acerca c al extremo (negro/blanco) que más contraste da hasta llegar a `want`."""
    end = (0, 0, 0) if lum(bg) > .4 else (255, 255, 255)
    for i in range(21):
        k = mix(c, end, i / 20)
        if ratio(k, bg) >= want: return k
    return None

def hue_name(rgb, dark, used):
    h, s, v = colorsys.rgb_to_hsv(*(x / 255 for x in rgb))
    if s < .12: base = "Slate"
    else:
        deg = h * 360
        base = next(n for lim, n in HUES if deg < lim) if deg < 361 else "Rose"
        if deg >= 345: base = "Crimson"
    name = f"{base} {'Night' if dark else 'Day'}"
    i = 0
    while name in used:
        name = f"{base} {NOUNS[i % len(NOUNS)]}{'' if i < len(NOUNS) else ' ' + str(i // len(NOUNS) + 1)}"
        i += 1
    used.add(name); return name

def button_style(design_md):
    """Forma de los botones según lo que dice el DESIGN.md del paquete: 'pill', 'square' o '' (por defecto: --r-sm)."""
    pos = neg = sq = 0
    try: lines = open(design_md, encoding="utf-8").read().splitlines()
    except OSError: return ""
    for ln in lines:
        l = ln.lower()
        if "button" not in l and "cta" not in l: continue
        if re.search(r"\b(not|never|no|avoid|without)\b[^.]{0,20}(pill|capsule|rounded)", l): neg += 1
        elif re.search(r"pill|capsule|fully.rounded|9999px|999px", l): pos += 1
        if re.search(r"\b0(px)? (border-)?radius|sharp|square corner|rectangular|angular|no rounding|zero radius", l): sq += 1
    if pos >= 2 and pos > neg and pos >= sq: return "pill"
    if sq >= 2 and sq > pos: return "square"
    return ""

def button_border(design_md):
    """¿El sistema de diseño EXIGE borde en sus botones? Solo si su DESIGN.md lo dice en varias líneas sobre botones
    (outlined/bordered/«1px solid»…) y no lo niega. Si no, los botones secundarios se distinguen por el relleno."""
    try: lines = open(design_md, encoding="utf-8").read().lower().splitlines()
    except OSError: return False
    yes = no = 0
    for l in lines:
        if not re.search(r"button|btn|cta", l): continue
        if re.search(r"(no|without|never|avoid|borderless)\W+(\w+\W+){0,2}(border|outline)|borderless", l): no += 1
        elif re.search(r"border|outline|ghost|stroke|\dpx solid", l): yes += 1
    return yes >= 2 and yes > no

def border_width(design_md):
    """Grosor de borde que usa el paquete en su DESIGN.md (p. ej. «2px solid»): 1px por defecto, 2px si domina."""
    try: txt = open(design_md, encoding="utf-8").read()
    except OSError: return 1
    ws = [float(w) for w in re.findall(r"(\d(?:\.\d)?)px solid", txt)]
    thick = sum(1 for w in ws if w >= 2); thin = sum(1 for w in ws if w <= 1)
    return 2 if thick >= 3 and thick > thin else 1

def shadow_of(t):
    """--elev-raised del paquete, con sus var() sustituidas; si no se puede leer, None."""
    v = t.get("--elev-raised", "").strip()
    if not v: return None
    if v == "none": return "none"
    for _ in range(4): v = re.sub(r"var\((--[\w-]+)\)", lambda m: t.get(m.group(1), "\0"), v)
    if "var(" in v or "color-mix" in v or len(v) > 200: return None
    return v

# ---- Tipografía: solo se usan familias empaquetadas en web/fonts (OFL). Las propietarias se asignan a una equivalente libre.
BUNDLED = ["Inter", "Fraunces", "JetBrains Mono", "Geist", "Geist Mono", "IBM Plex Sans", "DM Sans", "Space Grotesk", "Manrope", "Outfit",
           "Figtree", "Work Sans", "Rubik", "Roboto", "Source Sans 3", "Source Serif 4", "Lora", "Playfair Display", "IBM Plex Mono",
           "Roboto Mono", "Source Code Pro", "Press Start 2P"]
ALIAS = {"inter": "Inter", "inter variable": "Inter", "notioninter": "Inter", "geist": "Geist", "geist sans": "Geist", "geist mono": "Geist Mono",
         "geistmono": "Geist Mono", "ibm plex sans": "IBM Plex Sans", "ibm plex mono": "IBM Plex Mono", "jetbrains mono": "JetBrains Mono",
         "jetbrains-mono": "JetBrains Mono", "roboto": "Roboto", "roboto mono": "Roboto Mono", "source code pro": "Source Code Pro",
         "sourcecodepro": "Source Code Pro", "source sans pro": "Source Sans 3", "source sans 3": "Source Sans 3", "source serif pro": "Source Serif 4",
         "source serif 4": "Source Serif 4", "rubik": "Rubik", "outfit": "Outfit", "press start 2p": "Press Start 2P", "fraunces": "Fraunces",
         "dm sans": "DM Sans", "space grotesk": "Space Grotesk", "manrope": "Manrope", "figtree": "Figtree", "work sans": "Work Sans",
         "lora": "Lora", "playfair display": "Playfair Display"}
SANS_POOL = ["DM Sans", "Manrope", "Figtree", "Work Sans", "Space Grotesk", "IBM Plex Sans", "Geist", "Source Sans 3", "Outfit", "Rubik", "Roboto"]
SERIF_POOL = ["Fraunces", "Source Serif 4", "Playfair Display", "Lora"]
MONO_POOL = ["JetBrains Mono", "Geist Mono", "IBM Plex Mono", "Roboto Mono", "Source Code Pro"]
SERIF_HINT = re.compile(r"serif(?! *pro)|georgia|signifier|jjannon|waldenburg|freigeist|garamond|times|didot|playfair|lora", re.I)
GENERIC = {"system-ui", "-apple-system", "ui-sans-serif", "ui-monospace", "ui-serif", "sans-serif", "serif", "monospace", "arial", "helvetica",
           "helvetica neue", "segoe ui", "blinkmacsystemfont", "sf pro text", "sf pro display", "sf pro rounded", "sf pro icons", "arial black",
           "courier new", "monaco", "menlo", "consolas", "sf mono", "sfmono-regular", "georgia", "times new roman", "avenir next", "pingfang sc"}

def pick_font(stack, role, seed):
    """Devuelve la pila CSS: una familia empaquetada primero (la del paquete si es libre; si es propietaria, una equivalente
    elegida de forma estable), y detrás la pila original como respaldo."""
    names = [n.strip().strip("'\"") for n in re.split(r",(?![^(]*\))", stack) if n.strip()]
    first = next((n for n in names if n.lower() not in ("var",)), "")
    # Pilas del sistema (SF Pro en Apple, Segoe en Windows…): se respetan primero, con una libre empaquetada como respaldo
    f0 = first.lower()
    if role != "mono" and f0 in ("sf pro text", "sf pro display", "sf pro icons", "-apple-system", "blinkmacsystemfont", "system-ui", "sf pro rounded"):
        lead = "ui-rounded, -apple-system" if f0 == "sf pro rounded" else "-apple-system, BlinkMacSystemFont"
        fallback = "Figtree" if f0 == "sf pro rounded" else "Inter"
        return f'{lead}, "SF Pro Text", "{fallback}", system-ui, "Segoe UI", sans-serif'
    if role == "mono" and f0 in ("sf mono", "sfmono-regular", "ui-monospace"):
        return f'ui-monospace, "SF Mono", SFMono-Regular, "{MONO_POOL[zlib.crc32((seed + role).encode()) % len(MONO_POOL)]}", Menlo, monospace'
    chosen = None
    for n in names:
        if n.lower() in ALIAS: chosen = ALIAS[n.lower()]; break
        if n.lower() not in GENERIC and not n.lower().startswith(("system", "ui-")): break      # propietaria: se sustituye
        if role == "mono" and n.lower() in ("sf mono", "sfmono-regular"): break                 # SF Mono: solo en Mac, se sustituye
        if n.lower() in ("system-ui", "-apple-system", "ui-sans-serif", "ui-monospace", "sans-serif", "serif", "monospace"): break
    if not chosen:
        k = zlib.crc32((seed + role).encode())
        if role == "mono": pool = MONO_POOL
        elif role == "display" and SERIF_HINT.search(" ".join(names[:3])): pool = SERIF_POOL
        elif role == "body" and SERIF_HINT.search(names[0] if names else "") : pool = SERIF_POOL
        elif first.lower() in ("-apple-system", "system-ui", "arial", "helvetica", "helvetica neue", "ui-sans-serif", "segoe ui", "sf pro text", "sf pro display"):
            pool = ["Inter"]
        else: pool = SANS_POOL
        chosen = pool[k % len(pool)]
    tail = ", ".join(f'"{n}"' if " " in n and not n.startswith(("'", '"')) else n for n in names if n != chosen)
    generic = "ui-monospace, monospace" if role == "mono" else ("Georgia, serif" if chosen in SERIF_POOL else "system-ui, sans-serif")
    return f'"{chosen}", {tail}, {generic}' if tail else f'"{chosen}", {generic}'

def pack_name(pack_dir, fallback):
    """Nombre visible del tema: el del paquete (manifest.json), sin paréntesis («Claude (Anthropic)» → «Claude»)."""
    try: name = json.load(open(os.path.join(pack_dir, "manifest.json"), encoding="utf-8")).get("name") or ""
    except (OSError, ValueError): name = ""
    name = re.sub(r"\s*\([^)]*\)", "", name).strip()
    return name or fallback.replace("-", " ").title()

def build(t, btn="", bw=1, seed="", bd=False):
    g = lambda k: parse_color(t.get(k, ""))
    bg, surf, fg, fg2, muted, border, accent = (g(k) for k in ("--bg", "--surface", "--fg", "--fg-2", "--muted", "--border", "--accent"))
    if not all((bg, surf, fg, accent)): return None, "faltan colores"
    fg2 = fg2 or mix(fg, bg, .25); muted = muted or mix(fg, bg, .5); border = border or mix(bg, fg, .15)
    soft = g("--border-soft") or mix(bg, border, .5)
    # superficie con alfa (rgba): se compone sobre el fondo; si su polaridad choca con la del texto, se deriva del fondo
    ma = re.fullmatch(r"rgba\(\s*(\d+)[ ,]+(\d+)[ ,]+(\d+)[ ,/]+([\d.]+)\s*\)", t.get("--surface", "").strip().lower())
    if ma: surf = mix(bg, tuple(int(x) for x in ma.groups()[:3]), float(ma.group(4)))
    dark = lum(fg) > lum(bg)
    if ratio(fg, surf) < 4.5 and ratio(fg, bg) >= 4.5: surf = mix(bg, fg, .07)
    paper, card = (bg, surf) if dark else (surf, bg)
    if ratio(surf, bg) < 1.02 and not dark: paper = mix(bg, fg, .04)       # temas casi planos: marca el fondo
    sunk = mix(paper, fg, .06 if not dark else .10) if dark else mix(paper, fg, .05)
    if dark: sunk = mix(paper, (0, 0, 0), .35)
    fixes = []
    ink = fg
    if min(ratio(ink, paper), ratio(ink, card)) < 4.5:
        k = fix_against(ink, paper, 7); ink = k or ink; fixes.append("ink")
    if min(ratio(ink, paper), ratio(ink, card)) < 4.5: return None, "texto sin contraste"
    ink2 = fg2 if min(ratio(fg2, paper), ratio(fg2, card)) >= 4.5 else (fix_against(fg2, paper, 5.5) or ink)
    ink3 = muted if min(ratio(muted, paper), ratio(muted, card)) >= 3.2 else (fix_against(muted, paper, 3.4) or ink2)
    acc_ink = g("--accent-on") or ((255, 255, 255) if ratio((255, 255, 255), accent) >= ratio((0, 0, 0), accent) else (0, 0, 0))
    if ratio(acc_ink, accent) < 3.5:
        acc_ink = (255, 255, 255) if ratio((255, 255, 255), accent) >= ratio((0, 0, 0), accent) else (0, 0, 0); fixes.append("accent-ink")
    if ratio(acc_ink, accent) < 3.5: return None, "botón sin contraste"
    # el acento también se usa como texto/enlace sobre papel: si no se lee, se oscurece/aclara solo ese uso
    acc_text = accent if ratio(accent, card) >= 3 else (fix_against(accent, card, 3.2) or accent)
    if acc_text != accent:
        fixes.append("accent-text")   # --accent es a la vez relleno de botón y color de enlace: la etiqueta se recalcula
        acc_ink = max(((255, 255, 255), (0, 0, 0), acc_ink), key=lambda c: ratio(c, acc_text))
    if ratio(acc_ink, acc_text) < 3.5: return None, "botón sin contraste"
    accent_soft = mix(card, accent, .16 if not dark else .22)
    rule = soft if ratio(soft, paper) >= 1.08 else mix(paper, fg, .12)
    rule_strong = border if ratio(border, paper) >= 1.25 else mix(paper, fg, .22)
    cats = ((21, 122, 110), (201, 138, 18), (107, 79, 161)) if not dark else ((63, 181, 165), (224, 169, 58), (165, 138, 224))
    cats = [c if ratio(c, card) >= 3 else (fix_against(c, card, 3.2) or c) for c in cats]
    r = max(2, min(px(t.get("--radius-md"), 12), 22)); rs = max(0, min(px(t.get("--radius-sm"), 8), r))
    ok = g("--success") or (47, 125, 79); danger = g("--danger") or (180, 35, 58)
    ok = ok if ratio(ok, card) >= 3 else (fix_against(ok, card, 3.2) or ok)
    danger = danger if ratio(danger, card) >= 3 else (fix_against(danger, card, 3.2) or danger)
    tone = lambda c: hexc(mix(card, c, .16 if not dark else .22))
    fam = lambda k, dflt: (t.get(k) or dflt).replace("\n", " ").strip()
    sans = pick_font(fam("--font-body", "system-ui, sans-serif"), "body", seed)
    serif = pick_font(fam("--font-display", fam("--font-body", "system-ui, sans-serif")), "display", seed)
    mono = pick_font(fam("--font-mono", "ui-monospace, monospace"), "mono", seed)
    # forma: esquinas y trazo de iconos según la geometría real del paquete (0 = recto de verdad)
    pill_src = px(t.get("--radius-pill"), 9999)
    if r <= 4:   xs, pill, w, cap, join = 0, r, 1.5, "square", "miter"            # angular
    elif r <= 10: xs, pill, w, cap, join = min(rs, 3), (r if pill_src < 100 or r <= 8 else 99), 1.65, "butt", "miter"
    else:         xs, pill, w, cap, join = min(rs, 6), (99 if pill_src >= 100 else max(r, pill_src)), 2 if r >= 16 else 1.75, "round", "round"
    # botón: relleno visible → sin borde; el borde solo si el relleno no se distingue del fondo donde está (la tarjeta)
    btn_bg = sunk if ratio(sunk, card) >= 1.05 else card
    need_bd = bd          # solo si el propio sistema de diseño lo exige
    if not need_bd and ratio(btn_bg, card) < 1.05: btn_bg = mix(card, fg, .08)   # sin borde, el relleno tiene que verse
    r_btn = {"pill": "99px", "square": "0px"}.get(btn, "var(--r-sm)")
    sh = shadow_of(t) or ("0 1px 0 var(--rule), 0 8px 24px -16px rgba(0,0,0,.55)" if dark else "0 1px 0 var(--rule), 0 8px 24px -16px rgba(40,40,60,.28)")
    css = {"--paper": hexc(paper), "--card": hexc(card), "--sunk": hexc(sunk), "--ink": hexc(ink), "--ink-2": hexc(ink2),
           "--ink-3": hexc(ink3), "--rule": hexc(rule), "--rule-strong": hexc(rule_strong), "--accent": hexc(acc_text),
           "--accent-ink": hexc(acc_ink), "--accent-soft": hexc(accent_soft),
           "--teal": hexc(cats[0]), "--teal-soft": tone(cats[0]), "--gold": hexc(cats[1]), "--gold-soft": tone(cats[1]),
           "--plum": hexc(cats[2]), "--plum-soft": tone(cats[2]), "--danger": hexc(danger), "--ok": hexc(ok),
           "--k-percusion": hexc(acc_text), "--k-bajo": hexc(cats[1]), "--k-armonia": hexc(cats[2]), "--k-melodia": hexc(cats[0]),
           "--k-textura": hexc(ink3), "--k-fx": hexc(ink2),
           "--serif": serif, "--sans": sans, "--mono": mono, "--r": f"{r:g}px", "--r-sm": f"{rs:g}px", "--r-xs": f"{xs:g}px", "--r-pill": f"{pill:g}px", "--r-btn": r_btn, "--btn-fw": "500", "--btn-bg": hexc(btn_bg), "--btn-bd": hexc(rule_strong) if need_bd else "transparent", "--btn-bd-hover": hexc(rule_strong), "--bw": f"{bw}px",
           "--ico-w": f"{w:g}px", "--ico-cap": cap, "--ico-join": join, "--shadow": sh,
           "color-scheme": "dark" if dark else "light"}
    info = {"dark": dark, "swatch": [hexc(paper), hexc(card), hexc(ink), hexc(acc_text)], "radius": r, "fixes": fixes,
            "contrast": round(min(ratio(ink, paper), ratio(ink, card)), 1)}
    return (css, accent, dark, info), None

def main(argv):
    if len(argv) < 2: sys.exit(__doc__)
    src = os.path.join(argv[1], "design-systems")
    out = argv[argv.index("--out") + 1] if "--out" in argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web", "themes")
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.endswith(".css") or f == "index.json": os.remove(os.path.join(out, f))
    names = sorted(d for d in os.listdir(src) if os.path.isfile(os.path.join(src, d, "tokens.css")))
    order = [n for n in CURATED if n in names] + [n for n in names if n not in CURATED]
    used = {"Partitura"}; items = []; skipped = []
    # temas propios del repo (themes-src/<id>/theme.css): se copian tal cual, sin generar; el primero es el de serie
    own = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "themes-src")
    for tid in sorted(os.listdir(own)) if os.path.isdir(own) else []:
        css = open(os.path.join(own, tid, "theme.css"), encoding="utf-8").read()
        v = dict(re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", css))
        name = tid.capitalize()
        open(os.path.join(out, tid + ".css"), "w", encoding="utf-8").write(css)
        items.append({"id": tid, "name": name, "dark": "color-scheme: dark" in css, "group": "featured",
                      "swatch": [v["--paper"], v["--card"], v["--ink"], v["--accent"]], "contrast": round(ratio(parse_color(v["--ink"]), parse_color(v["--paper"])), 1),
                      "radius": float(v["--r"].replace("px", "")), "pill": v["--r-pill"], "cap": v["--ico-cap"], "btn": v["--r-btn"], "shape": "soft"})
    for n in order:
        res, why = build(read_tokens(os.path.join(src, n, "tokens.css")), button_style(os.path.join(src, n, "DESIGN.md")), border_width(os.path.join(src, n, "DESIGN.md")), n, button_border(os.path.join(src, n, "DESIGN.md")))
        if not res: skipped.append((n, why)); continue
        css, accent, dark, info = res
        label = pack_name(os.path.join(src, n), n)        # el nombre del propio paquete, sin logotipos (temas no oficiales)
        tid = re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-")
        body = "\n".join(f"  {k}: {v};" for k, v in css.items())
        open(os.path.join(out, tid + ".css"), "w", encoding="utf-8").write(
            f"/* Tema «{label}» · generado por tools/gen_themes.py (valores de diseño de open-design, Apache-2.0; ver NOTICE.md) */\n:root {{\n{body}\n}}\n")
        items.append({"id": tid, "name": label, "dark": dark, "group": "featured" if n in CURATED else "more",
                      "swatch": info["swatch"], "contrast": info["contrast"], "radius": info["radius"], "pill": css["--r-pill"], "cap": css["--ico-cap"], "btn": css["--r-btn"], "shape": "angular" if info["radius"] <= 4 else "soft"})
    json.dump({"default": "partitura", "themes": items}, open(os.path.join(out, "index.json"), "w"), indent=1)
    print(f"{len(items)} temas generados, {len(skipped)} descartados: {skipped}")

if __name__ == "__main__":
    main(sys.argv)
