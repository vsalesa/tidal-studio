#!/usr/bin/env python3
"""Genera los 6 temas «Sonic Pi» (web/themes/sonic-pi-*.css) y los añade a web/themes/index.json.
Valores tomados de design/sonic-pi-theme/ (spec propia inspirada en Sonic Pi; sin código, iconos ni fuentes de Sonic Pi).
Uso: python3 tools/gen_sonic_pi_themes.py"""
import json, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_themes as g

# id, nombre, oscuro, paper, card, sunk, ink, ink-2, ink-3, rule, rule-strong, accent, accent-ink, accent-soft, azul, oro, verde, peligro, btn-bg, btn-hover-borde
S = [
 ("sonic-pi-dark", "Sonic Pi Dark", True, "#000000", "#1e1e1e", "#0d0d0d", "#ededed", "#c4c4c4", "#9a9a9a", "#1e1e1e", "#5e5e5e", "#ff1493", "#ffffff", "#4a0f31", "#4c83ff", "#fbde2d", "#61ce3c", "#ff4d4d", "#2a2a2a", "#4c83ff"),
 ("sonic-pi-light", "Sonic Pi Light", False, "#ffffff", "#ededed", "#f5f5f5", "#000000", "#3c3c3c", "#5e5e5e", "#ededed", "#d3d3d3", "#ff1493", "#ffffff", "#ffd6ea", "#1e68c8", "#a35c00", "#2f7d17", "#d40000", "#e2e2e2", "#1e90ff"),
 ("sonic-pi-high-contrast", "Sonic Pi High Contrast", False, "#ffffff", "#ececec", "#ffffff", "#000000", "#000000", "#2b2b2b", "#575757", "#000000", "#99004a", "#ffffff", "#f0cfdf", "#003cc7", "#4f4303", "#285516", "#b00000", "#dcdcdc", "#003cc7"),
 ("sonic-pi-mild-dark", "Sonic Pi Mild Dark", True, "#1e1e1e", "#2e2e2e", "#171717", "#d4d4d4", "#b8b8b8", "#9aa89a", "#3a3a3a", "#4d4d4d", "#ce9178", "#1e1e1e", "#4a3a33", "#9cdcfe", "#fad870", "#6a9955", "#ff7396", "#3a3a3a", "#ce9178"),
 ("sonic-pi-phosphor", "Sonic Pi Phosphor", True, "#0a0e0a", "#12210f", "#060706", "#64d450", "#4fb23f", "#3e8f34", "#1d291b", "#3b7d2f", "#39ff14", "#0a0e0a", "#1c4a14", "#f5c451", "#f5c451", "#5fb550", "#f5c451", "#1b3016", "#39ff14"),
 ("sonic-pi-signal", "Sonic Pi Signal", True, "#000000", "#141414", "#0d0d0d", "#ffffff", "#d0d0d0", "#9a9a9a", "#2a2a2a", "#4a4a4a", "#1e90ff", "#000000", "#0b3560", "#1e90ff", "#ffd700", "#ffd700", "#ffd700", "#2a2a2a", "#1e90ff"),
]
SANS = 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
MONO = 'ui-monospace, "SF Mono", Menlo, "Bitstream Vera Sans Mono", monospace'

def main():
    idx_path = os.path.join(ROOT, "web", "themes", "index.json")
    idx = json.load(open(idx_path, encoding="utf-8"))
    idx["themes"] = [t for t in idx["themes"] if not t["id"].startswith("sonic-pi-")]
    for (i, name, dark, paper, card, sunk, ink, ink2, ink3, rule, rs, acc, accink, accsoft, blue, gold, green, danger, btn, bhov) in S:
        c = g.parse_color
        assert g.ratio(c(ink), c(paper)) >= 4.5 and g.ratio(c(ink), c(card)) >= 4.5, i
        assert g.ratio(c(accink), c(acc)) >= 3.5, i
        v = [("--paper", paper), ("--card", card), ("--sunk", sunk), ("--ink", ink), ("--ink-2", ink2), ("--ink-3", ink3),
             ("--rule", rule), ("--rule-strong", rs), ("--accent", acc), ("--accent-ink", accink), ("--accent-soft", accsoft),
             ("--teal", blue), ("--teal-soft", accsoft), ("--gold", gold), ("--gold-soft", accsoft), ("--plum", green), ("--plum-soft", accsoft),
             ("--danger", danger), ("--ok", green),
             ("--k-percusion", acc), ("--k-bajo", gold), ("--k-armonia", green), ("--k-melodia", blue), ("--k-textura", ink3), ("--k-fx", ink2),
             ("--serif", SANS), ("--sans", SANS), ("--mono", MONO),
             ("--r", "8px"), ("--r-sm", "4px"), ("--r-xs", "0px"), ("--r-pill", "999px"), ("--r-btn", "4px"),
             ("--btn-fw", "500"), ("--btn-bg", btn), ("--btn-bd", "transparent"), ("--btn-bd-hover", bhov), ("--bw", "2px" if i != "sonic-pi-high-contrast" else "2px"),
             ("--ico-w", "2px"), ("--ico-cap", "square"), ("--ico-join", "miter"), ("--shadow", "none"), ("color-scheme", "dark" if dark else "light")]
        css = f"/* Tema «{name}» · generado por tools/gen_sonic_pi_themes.py (spec propia en design/sonic-pi-theme/, inspirada en Sonic Pi; sin código, iconos ni fuentes suyos) */\n:root {{\n" + "".join(f"  {k}: {x};\n" for k, x in v) + "}\n"
        open(os.path.join(ROOT, "web", "themes", i + ".css"), "w", encoding="utf-8").write(css)
        idx["themes"].append({"id": i, "name": name, "dark": dark, "group": "more", "swatch": [paper, card, ink, acc],
                              "contrast": round(g.ratio(c(ink), c(paper)), 1), "radius": 4.0, "pill": "999px", "cap": "square", "btn": "4px", "shape": "angular"})
    json.dump(idx, open(idx_path, "w", encoding="utf-8"), indent=1, ensure_ascii=False); open(idx_path, "a").write("\n")
    print("ok", len(S))
main()
