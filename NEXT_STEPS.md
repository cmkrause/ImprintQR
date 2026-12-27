# ImprintQR next steps

[Phase 1 software validation](experiments/phase1.md) and [Phase 2 ranking](specification/algorithm.md) are complete. Physical testing is deferred until a printer is available.

Phase 3C.1a selected [Tiny5 3.003](experiments/font-review.md). Phases 3A–3C cover compatibility, API review and editable text designs. See the [compatibility guide](README.md#compatibility-helpers) for the tested Python and browser calls.

Phase 3C.1b added original destination checks, explicit settings-only recovery, MIT licensing and distribution notice tests.

[Phase 3D](experiments/package-validation.md) verified local packages, byte grids, Unicode and independent decoding. Follow up on hosted CI results. The simulated comparison did not establish a scan advantage for resilient mode.

[Phases 3E.1–3](experiments/resilience/README.md) measured the mask-selection ceiling. Keep Studio and releases queued while evaluating resilience.

- [3E.4a](experiments/resilience/structure.md) measured structural damage. Fewest damaged codewords led the standalone rules.
- [3E.4b](experiments/resilience/rules.md) compared six rules. Carry B forward with A and plain codeword count as controls. Preserve the complete imprint and its legibility. Drop pattern repairs that alter lettering or background. Review side-by-side outlines and other visual regressions before adoption.
- [3E.4c.1](experiments/resilience/repeats.md) found clean scale-dependent failures. Prioritize exact clean reads over ranking.
- [3E.4c.2](experiments/resilience/strict.md) achieved exact clean PNG reads across the development set with one spare codeword per block and bounded growth. Keep this provisional until independent validation.
- [3E.4c.3](experiments/resilience/production.md) implemented independent selection and export verification.
- **3E.4c.4** Benchmark both profiles, including large exports and browser responsiveness. Freeze policy before independent validation.
- **3E.4c.4** Benchmark the validation cost and freeze a policy before holdout evaluation.
- **3E.4d** Consider alternate levels only if needed and only where lettering retains its physical size and readability.
- **3E.5** Freeze one candidate and the evaluation before using the 72 reserved designs once. Target at least 10% relative failure reduction versus fast per cross-decoder direction, no clean regressions and report uncertainty. Add a fresh decoder if feasible. Inconclusive evidence warrants more independent cases before claiming an advantage.
- **3E.6** Physical validation when a printer is available.

1. **Phase 4 — Studio and documentation.** Verify mobile interaction, add worked examples and reference pages, then deploy Pages when approved.
2. **Phase 5 — Release.** Recheck release notices, set up trusted publishing, tag releases and add citation metadata.

Before making scan-quality claims, print the Phase 1 sheet and compare both profiles on additional paired designs. Record device, print size, lighting, readability and exact scan results.

Plan synchronized feature releases and independent patches. Verify Python 3.10+ on Linux, macOS and Windows, Node generation, and modern desktop and mobile browsers before advertising support. Keep graphical imprints for a future release.
