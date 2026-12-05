# Themes

The color, radius and font values in these `*.css` files were derived by `tools/gen_themes.py` from the
`design-systems/*/tokens.css` files of the open-design project (https://github.com/nexu-io/open-design),
licensed under the Apache License 2.0. Only design values (colors, radii, typefaces, shadows) were taken. Each theme is named after the design system it is inspired by; no logos or brand marks are used. **These are unofficial themes and are not affiliated with, endorsed by or sponsored by any of those brands**; all names belong to their owners. Each theme was checked for text contrast (WCAG AA) and adjusted or dropped if it failed.
To add or refresh themes: `python3 tools/gen_themes.py /path/to/open-design`.
