# ImprintQR next steps

[Phase 1 software checks](experiments/phase1.md) are complete. The remaining field check is the printed phone test.

1. **Expand validation.** Add realistic synthetic form links, longer and three-line labels, low-contrast ink, non-ASCII payloads, and cases near capacity. Collect physical phone and print results at fixed sizes and record both lettering legibility and scan success.
2. **Evaluate encoder migration.** Compare explicit byte mode against automatic segmentation and Segno on symbol size, latency and exact recovery. Preserve a path for reproducing old images. Add approved raw matrix fixtures to CI.
3. **Improve ranking.** Reuse the first clean pass, skip scoring if only one mask passes, and test the Python penalty tie-break. Compare each change on held-out cases before selecting defaults.
4. **Stabilize the API.** Define consistent options, metadata, failure behavior and profile names across Python and JavaScript. Verify wheel, npm tarball and standalone browser installation in clean environments.
5. **Prepare release.** Choose a project license and review bundled notices. Update the specification, examples and version history. Validate the Studio on mobile and deploy Pages when ready. Publish tagged releases to PyPI and npm after registry setup.
