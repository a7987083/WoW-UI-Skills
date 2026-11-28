# V1 contract

- Source image coordinate system: top-left, pixel units. canvas is logical window size; source crop coordinates are absolute image pixels. Canvas may differ from source size.
- Controls: id (ASCII identifier), kind (label/button/input/toggle/close), x/y/w/h (integer), text (UTF-8). Optional align_group enforces identical width/height and x across vertical groups. Controls may not overlap. In V1 a flat layout is intentional.
- Theme: background, border, accent, text, danger are #RRGGBB. Background defaults to a procedural opaque rounded rectangle. Optional background_crop [x,y,w,h] must match canvas size exactly and contain no live text/controls. AI must attest clean by background_crop_clean=true; this is not an automated image cleanliness guarantee.
- TGA: RGBA, uncompressed, pad to next power-of-two, cap 1024 for conservative V1, top-left anchored, UV uses valid width/height. PNG preview uses exact unpadded pixels. No external assets or fonts bundled.
- Lua: use old common Frame API, closures not modern event arguments, no length operator or modern Lua syntax. 1.12 TOC 11200; 1.14 requires explicit 114xx number. Runtime still unverified.
- Demo UI emits callback by id via <addon>.OnAction(id,value). It does not implement business functionality. Existing addon integration must preserve events, persisted variables, behavior and tests. No blind overwrite.
- Audit verifies bounds, overlap, alignment groups, identifiers and TGA byte/pixel properties. Browser font metrics and game scaling/interaction require separate visual/manual checks.
