"""Temas de la web: cada archivo generado define todas las variables, es legible y el índice cuadra."""
import json, os, re, sys, unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
THEMES = os.path.join(ROOT, "web", "themes")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import gen_themes as g

NEEDED = ["--paper", "--card", "--sunk", "--ink", "--ink-2", "--ink-3", "--rule", "--rule-strong", "--accent", "--accent-ink",
          "--accent-soft", "--teal", "--gold", "--plum", "--danger", "--ok", "--serif", "--sans", "--mono", "--r", "--r-sm", "color-scheme"]


def vars_of(path):
    txt = open(path, encoding="utf-8").read()
    return dict(re.findall(r"(--[\w-]+|color-scheme)\s*:\s*([^;]+);", txt))


class ThemesTest(unittest.TestCase):
    def setUp(self):
        self.index = json.load(open(os.path.join(THEMES, "index.json")))

    def test_index_matches_files(self):
        ids = [t["id"] for t in self.index["themes"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(ids), 21)
        self.assertEqual(sorted(ids), sorted(f[:-4] for f in os.listdir(THEMES) if f.endswith(".css")))
        self.assertEqual(ids[0], "partitura")   # el de serie, definido como los demás

    def test_every_theme_is_complete_and_readable(self):
        for t in self.index["themes"]:
            v = vars_of(os.path.join(THEMES, t["id"] + ".css"))
            for k in NEEDED:
                self.assertIn(k, v, f"{t['id']} sin {k}")
            ink, paper, card = (g.parse_color(v[k]) for k in ("--ink", "--paper", "--card"))
            self.assertGreaterEqual(g.ratio(ink, paper), 4.5, t["id"])
            self.assertGreaterEqual(g.ratio(ink, card), 4.5, t["id"])
            self.assertGreaterEqual(g.ratio(g.parse_color(v["--accent-ink"]), g.parse_color(v["--accent"])), 3.5, t["id"])
            self.assertEqual(v["color-scheme"].strip(), "dark" if t["dark"] else "light")

    def test_partitura_matches_default_root(self):
        css = open(os.path.join(ROOT, "web", "style.css"), encoding="utf-8").read()
        root = css[css.index(":root {"):css.index("}", css.index(":root {"))]
        base = dict(re.findall(r"(--[\w-]+|color-scheme)\s*:\s*([^;]+);", re.sub(r"/\*.*?\*/", "", root)))
        self.assertEqual(vars_of(os.path.join(THEMES, "partitura.css")), base)

    def test_fonts_are_bundled(self):
        fonts = open(os.path.join(ROOT, "web", "fonts", "fonts.css"), encoding="utf-8").read()
        have = set(re.findall(r'font-family: "([^"]+)"', fonts))
        for f in re.findall(r'url\("([^"]+)"\)', fonts):
            self.assertTrue(os.path.isfile(os.path.join(ROOT, "web", "fonts", f)), f)
        generic = {"system-ui", "ui-monospace", "monospace", "-apple-system", "ui-rounded"}
        for t in self.index["themes"]:
            v = vars_of(os.path.join(THEMES, t["id"] + ".css"))
            for k in ("--sans", "--serif", "--mono"):
                first = v[k].split(",")[0].strip().strip('"\'')
                self.assertTrue(first in have or first in generic, f"{t['id']} {k}: {first}")

    def test_themes_are_named_after_their_pack_without_logos(self):
        names = [t["name"] for t in self.index["themes"]]
        self.assertEqual(len(names), len(set(names)))
        self.assertIn("Apple", names)
        self.assertFalse([n for n in names if "(" in n or "Anthropic" in n])
        self.assertFalse(os.path.exists(os.path.join(THEMES, "logo.svg")))

    def test_low_contrast_theme_is_fixed_or_dropped(self):
        t = {"--bg": "#ffffff", "--surface": "#f5f5f5", "--fg": "#cccccc", "--accent": "#0071e3"}
        res, why = g.build(t)
        if res:
            self.assertGreaterEqual(g.ratio(g.parse_color(res[0]["--ink"]), g.parse_color(res[0]["--paper"])), 4.5)
        else:
            self.assertTrue(why)


if __name__ == "__main__":
    unittest.main()
