# ImprintQR next steps

[Phase 1 software validation](experiments/phase1.md) and [Phase 2 ranking](specification/algorithm.md) are complete. Physical testing is deferred until a printer is available.

Phase 3C.1a selected [Tiny5 3.003](experiments/font-review.md). Phases 3A–3C cover compatibility, API review and editable text designs. See the [compatibility guide](README.md#compatibility-helpers) for the tested Python and browser calls.

Phase 3C.1b added original destination checks, explicit settings-only recovery, MIT licensing and distribution notice tests.

[Phase 3D](experiments/package-validation.md) verified local packages, byte grids, Unicode and independent decoding. Follow up on hosted CI results. The simulated comparison did not establish a scan advantage for resilient mode.

1. **Phase 4 — Studio and documentation.** Verify mobile interaction, add worked examples and reference pages, then deploy Pages when approved.
2. **Phase 5 — Release.** Recheck release notices, set up trusted publishing, tag releases and add citation metadata.

Before making scan-quality claims, print the Phase 1 sheet and compare both profiles on additional paired designs. Record device, print size, lighting, readability and exact scan results.

Plan synchronized feature releases and independent patches. Verify Python 3.10+ on Linux, macOS and Windows, Node generation, and modern desktop and mobile browsers before advertising support. Keep graphical imprints for a future release.
