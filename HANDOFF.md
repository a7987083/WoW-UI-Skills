# Handoff
Main initial baseline 828e8b81804e591c122d290a9e4d99cb752d9423. Development branch dev/image-to-ui-v1. Follow README and SKILL.md. Generator lives under skills/wow-image-to-ui/scripts/build.py. Semantic layout is supplied by AI, not by an autonomous detector. Current validation is static; no target client or original Buff filter source available. Inspect branch HEAD and CI before continuing.

V2 stage 1 adds scripts/image_art.py; source image affects default sample-mode output; agent may provide crop/tile clean rectangles. Verify latest CI before delivery; source fidelity and client runtime remain unverified.

V2 stage 2 adds scripts/normalize_layout.py. Explicit disjoint groups only; post-normalization validate() is mandatory. Review audit normalization and layout.normalized.json. See layout-skewed.json and tests/test_normalize.py. No client verification.
