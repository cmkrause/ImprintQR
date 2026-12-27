# ImprintQR next steps

[Phase 1 software validation](experiments/phase1.md) and [Phase 2 ranking](specification/algorithm.md) are complete. Physical testing is deferred until a printer is available.

Phase 3C.1a selected [Tiny5 3.003](experiments/font-review.md). Phases 3A–3C cover compatibility, API review and editable text designs. See the [compatibility guide](README.md#compatibility-helpers) for the tested Python and browser calls.

1. **Phase 3C.1b — Import verification and licensing.** Verify original destinations before restoring settings and finish distribution notices.
2. **Phase 3D — Package and API validation.** Test installed wheels, npm tarballs and standalone browser use in clean environments. Review options, errors, metadata, capacity boundaries and Unicode. Add fixed byte-grid fixtures and a broader independent decoder sweep for the new sampler.
3. **Phase 4 — Studio and documentation.** Verify mobile interaction, add worked examples and reference pages, then deploy Pages when approved.
4. **Phase 5 — Release.** Review provenance and the proposed MIT license, review notices, set up trusted publishing, tag releases and add citation metadata.

Before making scan-quality claims, print the Phase 1 sheet and compare both profiles on additional paired designs. Record device, print size, lighting, readability and exact scan results.

Plan synchronized feature releases and independent patches. Verify Python 3.10+ on Linux, macOS and Windows, Node generation, and modern desktop and mobile browsers before advertising support. Keep graphical imprints for a future release.
