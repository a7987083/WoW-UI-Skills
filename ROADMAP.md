# Roadmap
- V1: agent semantic extraction, validated fixed-window manifest, procedural skin or clean crop, TGA, Lua demo, HTML preview, ZIP, regression tests.
- Next: automatic visual region proposal and geometry normalization, richer schema, Atlas, nine-slice, scroll/list, Lua 5.0 compiler check, screenshot comparison, existing addon callback migration.
- Acceptance: real Buff filtering source; preserve SavedVariables, event flow and semantics; test 1.12 then explicit 1.14 build and UI scale / Chinese font. No real-client success claim until evidence exists.

- V2 stage 1: image-derived sampling, clean crop/tile, derived states and dedup implemented; pending geometry solver, segmentation proposals, real-image acceptance, Lua/client verification.

- V2 stage 2: explicit bounded row/column/mirror/center normalization with before/after provenance and shared rendering. Next: real-image fixture, optical edge and text validation, more flexible grouping, Lua/client verification.

- V2 stage 3: bounded mask/donor reconstruction with border protection and pixel-preservation tests. Next: real screenshot fixture, texture atlas/nine-slice, optical and text validation, target Lua/client verification.

- Stage 4: optional atlas with gutters and logical UV descriptors, nine-slice skins for window and controls, reference resize and asset roundtrip tests. Next stage 5: dynamic controls and business callback migration; stage 6: exact Lua/API/client validation.

- Stage 4.1A: layered-v1 static manifest and renderer, shared art/atlas/TGA, ordered nested layers and opaque base, atomic output. 4.1B: contour alpha and state machine; 4.1C: client font fitting; 4.1D: residual glyphs and high-resolution art; 4.1E: generalization/strict mocks; 4.1F: four-theme re-generation and client regression. Do not advance stage 5 until visual acceptance.
