# Vendored A2UI v0.9 JSON schemas

Copied unchanged from https://github.com/a2ui-project/a2ui (Apache License 2.0, see `LICENSE-A2UI.txt`):

- `server_to_client.json`  <- `specification/v0_9/json/server_to_client.json`
- `common_types.json`     <- `specification/v0_9/json/common_types.json`
- `basic_catalog.json`    <- `catalogs/basic/v0_9/catalog.json`

Used by `tests/test_components.py` to validate everything `server/components.py` emits. The runtime does not need them.
The envelope refers to `catalog.json`; the tests map that name to the generated `tidal-studio` catalog
(`components.a2ui_catalog()`), which re-exports the basic components and adds ours.
A2UI 1.0 is still a release candidate: when it is final, only `server/components.py` and these files change.
