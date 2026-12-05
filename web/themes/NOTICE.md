# Themes

The color, radius and font values in these `*.css` files were derived by `tools/gen_themes.py` from the
`design-systems/*/tokens.css` files of the open-design project (https://github.com/nexu-io/open-design),
licensed under the Apache License 2.0. Only design values were taken; the names and marks of the original
brands are not used. Each theme was checked for text contrast (WCAG AA) and adjusted or dropped if it failed.
To add or refresh themes: `python3 tools/gen_themes.py /path/to/open-design`.
