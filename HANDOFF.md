# Handoff
Main initial baseline 828e8b81804e591c122d290a9e4d99cb752d9423. Development branch dev/image-to-ui-v1. Follow README and SKILL.md. Generator lives under skills/wow-image-to-ui/scripts/build.py. Semantic layout is supplied by AI, not by an autonomous detector. Current validation is static; no target client or original Buff filter source available. Inspect branch HEAD and CI before continuing.

V2 stage 1 adds scripts/image_art.py; source image affects default sample-mode output; agent may provide crop/tile clean rectangles. Verify latest CI before delivery; source fidelity and client runtime remain unverified.

V2 stage 2 adds scripts/normalize_layout.py. Explicit disjoint groups only; post-normalization validate() is mandatory. Review audit normalization and layout.normalized.json. See layout-skewed.json and tests/test_normalize.py. No client verification.

V2 stage 3 adds scripts/repair_art.py and repair mode in image_art.py. Coordinates are source-absolute; normalize_layout must preserve explicit repair rect. Check audit art.repair entries and synthetic repair fixture. No claims of automatic text detection or real-client validation.

Stage 4 adds scripts/atlas.py, scripts/nine_slice.py and optional manifest fields. See examples/layout-atlas.json and tests/test_atlas_nine.py. Atlas default off for compatibility; runtime skin code uses native Texture anchors and UV, no modern API. Confirm latest CI and real-client behavior before stable release.

Stage 4.1A: scripts/layered.py is dispatched by build.py only for layout_format=layered-v1. Read references/layered.md; fixture and tests prove nested geometry, interactive non-overlap, no alpha holes, atlas roundtrip and failed-build cleanup. Four real references not yet regenerated; do not use the old four-theme clean.png as clean background. Continue 4.1B before full visual acceptance.
