# Development changelog
- V1 initial implementation: master skill, contract, example layout, Python deterministic TGA/Lua/HTML/ZIP generator, static validation, unit tests.
- No third-party art or code vendored; Pillow dependency only.

- V2 first stage: mapped image sampling, verified-bounds clean crop/tile, alpha-preserving state generation, shared texture assets, image-source provenance and regression tests.

- V2 second stage: bounded deterministic layout normalization, row/column equal spacing, mirror and center constraints, source-region preservation, normalized manifest and audit trace; skewed example and regression coverage.

- V2 third stage: repair art mode, explicit clean donor copy/mirror/tile, protected border, strict mask validation, reconstruction provenance, patterned synthetic fixture and pixel-level regression tests.

- Stage 4: deterministic multi-page atlas, extruded RGBA gutters, standalone fallback, logical UV mapping, atlas-aware state changes, anchored nine-slice skins and resize preview, pixel roundtrip and regression tests.

- Stage 4.1A: added explicit parent-relative layered-v1 manifest, background composition without holes, shared sprite/atlas/TGA pipeline, ordered nested static layers, live text, atomic publication and automated regression tests. Flat generator retained.
