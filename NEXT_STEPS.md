# ImprintQR next steps

[Phase 1 software validation](experiments/phase1.md) and [Phase 2 ranking](specification/algorithm.md) are complete. Physical testing is deferred until a printer is available.

Both libraries now share the preview option names and defaults. Before freezing the API, evaluate narrow Python `make` and browser `toCanvas` helpers against real caller examples. Document supported arguments and return types before promising compatibility.

1. **Phase 3 — Package and API validation.** Test installed wheels, npm tarballs and standalone browser use in clean environments. Review options, errors, metadata, capacity boundaries and Unicode. Add fixed byte-grid fixtures and a broader independent decoder sweep for the new sampler.
2. **Phase 4 — Studio and documentation.** Verify mobile interaction, add worked examples and reference pages, then deploy Pages when approved.
3. **Phase 5 — Release.** Choose the project license, review notices, set up trusted publishing, tag releases and add citation metadata.

Before making scan-quality claims, print the Phase 1 sheet and compare both profiles on additional paired designs. Record device, print size, lighting, readability and exact scan results.
