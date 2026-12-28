# ImprintQR next steps

[4I.4d.3–5](experiments/alternatives/) found a passing same-version mask for nine of ten difficult designs across both SDKs and every tested condition. Keep selection 0.7. For 4I.4d.6, evaluate cheap mask ranking features on broader development inputs, grouping splits by payload. Compare against current selection on both previously successful and difficult cases, including rotations and fixed-width blur. Preserve text, correction reserve, and version limits. Treat 877 separately. Keep broad multiple-code detection on import. Freeze any proposed rule before 4I.5 confirmation.

[4I.4d.1–2](experiments/alignment/) isolates alignment interference and two sources of incorrect reader output.

[4I.4c](experiments/density/) suggests testing at four captured pixels per module. Neither proposed target consistently reached 99%. Check physical scans before turning the heuristic into Studio guidance.

[4I.4a–b](experiments/mask-blur/) keeps selection 0.7. Reserve seed 492711 for independent confirmation and validate recommendations with real devices.

[Phase 4I.1–3](experiments/mobile/) isolated the four clean ML Kit misses and aligned the two generators on all 1,000 cases with selection 0.7.

[Phase 4H](experiments/paired/) found a measurable cost from lettering, especially at 144 pixels. Next compare actual phone scans on screens, projectors and paper at matched sizes. Keep seed 492711 untouched for confirmation after changes.

[Phase 1 software validation](experiments/phase1.md) and [Phase 2 ranking](specification/algorithm.md) are complete. Physical testing is deferred until a printer is available.

Phase 3C.1a selected [Tiny5 3.003](experiments/font-review.md). Phases 3A–3C cover compatibility, API review and editable text designs. See the [compatibility guide](README.md#compatibility-helpers) for the tested Python and browser calls.

Phase 3C.1b added original destination checks, explicit settings-only recovery, MIT licensing and distribution notice tests.

[Phase 3D](experiments/package-validation.md) verified local packages, byte grids, Unicode and independent decoding. Follow up on hosted CI results. The simulated comparison did not establish a scan advantage for resilient mode.

[Phases 3E.1–3](experiments/resilience/README.md) measured the mask-selection ceiling. The current production decision is recorded in 3E.5f.

- [3E.4a](experiments/resilience/structure.md) measured structural damage. Fewest damaged codewords led the standalone rules.
- [3E.4b](experiments/resilience/rules.md) compared six rules. Carry B forward with A and plain codeword count as controls. Preserve the complete imprint and its legibility. Drop pattern repairs that alter lettering or background. Review side-by-side outlines and other visual regressions before adoption.
- [3E.4c.1](experiments/resilience/repeats.md) found clean scale-dependent failures. Prioritize exact clean reads over ranking.
- [3E.4c.2](experiments/resilience/strict.md) achieved exact clean PNG reads across the development set with one spare codeword per block and bounded growth. Keep this provisional until independent validation.
- [3E.4c.3](experiments/resilience/production.md) implemented independent selection and export verification.
- [3E.4c.4](experiments/performance/README.md) benchmarked both profiles and retained strict validation. Keep the one-word reserve, artwork and bounded recovery fixed. Defer alternate levels unless new evidence warrants them.
- [3E.5](experiments/validation/README.md) completed the frozen run. Both strict modes passed clean checks with the two primary decoders. Ranking had mixed results. The 72 cases are now historical.
- [3E.5a](experiments/compatibility/README.md) found clean alternatives for both ZBar misses and six related cases across 12 reader configurations. The adaptive search is diagnostic only.
- [3E.5b](experiments/offset/README.md) compared offsets and masks. Keep centering by default. Review the four visual pairs and prototype opt-in axis-only recovery capped at two modules.
- [3E.5c](experiments/destinations/README.md) isolated Unicode interpretation and a legacy reader defect. Test explicit UTF-8 ECI for non-ASCII data in both implementations, with capacity, reserve and mixed-reader regression checks before adoption.
- [3E.5d](experiments/centered/README.md) supports UTF-8 ECI for non-ASCII byte mode. Centered retries lost reads outside the screen. Keep the native screening panel experimental and movement disabled.
- [3E.5e](experiments/packages/README.md) tested isolated packages. Recommend a single public ranked path, with fast retained as an internal comparison. The profile decision was implemented in 3E.5f.
- [3E.5f](experiments/batch/README.md) implemented selection 0.6. The [prepublication audit](experiments/prepublication.md) standardized editable files on format 1. Both libraries and Studio now use one centered, ranked search. Proceed to Studio while waiting for physical tests.
- **3E.6** Physical validation when a printer is available. Include readability and scan distance, especially on designs where the grid grew.

1. **Phase 4 — Studio and documentation.** 4A and 4B introduced the monochrome Studio layout, scannable header logo, responsive editor and optional technical details. 4C moved live generation, imports, validation and export to a reusable Web Worker with stale-result protection. 4D added persistent preferences and per-design export sizing. 4E added drag-and-drop, replacement confirmation, import recovery and download naming. 4F added six editable examples, a practical guide, developer reference and credits. [4G](experiments/studio-audit.md) audited the Studio and resource pages, improved keyboard navigation and added background comparisons and close-ups for all six designs. Complete the deferred physical scan checks before making print reliability claims.
2. **Phase 5 — Release.** Recheck release notices, set up trusted publishing, tag releases and add citation metadata.

Before making scan-quality claims, print the Phase 1 sheet and compare current designs with matching plain controls. Record device, print size, lighting, readability and exact scan results.

Plan synchronized feature releases and independent patches. Verify Python 3.10+ on Linux, macOS and Windows, Node generation, and modern desktop and mobile browsers before advertising support. Keep graphical imprints for a future release.
