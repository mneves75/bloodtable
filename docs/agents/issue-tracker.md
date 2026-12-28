# Local Issue Tracker Convention

BloodTable uses local Markdown files instead of an external tracker.

- **Specs:** `docs/specs/<feature>/spec.md` (kept after feature completion).
- **Tickets:** `docs/specs/<feature>/issues/<NN>-<slug>.md`, numbered from `01` in dependency order (blockers first).
  - Status values: `ready-for-agent`, `in-progress`, `done`.
  - Each ticket lists its `**Blocked by:**` edges explicitly.
  - Delete ticket files in the finishing commit once all criteria are verified; keep `spec.md`.
