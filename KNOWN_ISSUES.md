# Known issues
- No autonomous semantic detector; AI supplies manifest including source_window and clean crop/tile regions. Default sample mode preserves color only; no arbitrary occluded-pixel reconstruction. Real screenshot fidelity remains unverified.
- Bounded explicit normalization corrects semantic groups; no implicit group inference, overlapping groups, global solver or optical edge alignment. Rejects unresolved conflicts. Content dedup, atlas and nine-slice implemented; see stage 4 limitations.
- Preview uses browser fonts; WoW font rendering and UI scale differ.
- Demo event callbacks are placeholders for actual business integration; no original addon regression.
- 1.12 and 1.14 Lua API/TOC runtime verification outstanding. No Lua compiler in local environment.

- Masked repair supports explicit clean donors only. No autonomous text segmentation, generative inpainting, seam-quality metrics or exact recovery of obscured original art. Clean attestations require agent inspection; generated synthetic fixture is not real-client visual acceptance.

- Atlas and nine-slice implemented; no real GPU/client sampling or browser screenshot validation. Sliced controls require valid minimum dimensions on external resize; layout is not reflowed. Use SetControlEnabled wrapper for sliced buttons; no unconditional modern OnEnable/OnDisable handlers. Client behavior remains unverified.

- Four-theme experimental acceptance build uses rectangular opaque buttons over punched-out backgrounds and hardcoded theme coordinates. Layered-v1 fixes the architectural hole mechanism but does not yet re-generate those four references. Button alpha/state handling, font fitting, pixel cleanup, transparent whole-window shapes, layered normalization/nine-slice and real-client API verification remain open. Normal-only layered prototype is intentional.
