# Known issues
- No autonomous semantic detector; AI supplies manifest including source_window and clean crop/tile regions. Default sample mode preserves color only; no arbitrary occluded-pixel reconstruction. Real screenshot fidelity remains unverified.
- Bounded explicit normalization corrects semantic groups; no implicit group inference, overlapping groups, global solver or optical edge alignment. Rejects unresolved conflicts. Content dedup implemented; no atlas or nine-slice yet.
- Preview uses browser fonts; WoW font rendering and UI scale differ.
- Demo event callbacks are placeholders for actual business integration; no original addon regression.
- 1.12 and 1.14 Lua API/TOC runtime verification outstanding. No Lua compiler in local environment.
