# Phase 4G · Studio review

## Comparison gallery

The selector changes all six examples together. The first three have unequal line widths. At the time of this review, CHECK IN, TRY IT and TRAIL MAP each produced three distinct patterns. MENU and 204 produced identical artwork in all three modes. QR changed only in Outline. Compare the artwork without metadata because two identical images can still have different saved background settings.

The close-up uses the center of the real SVG at a common scale of 29 QR squares across the crop. The original SVG remains intact. Editing and downloading use the selected background. Opening a gallery design accepts only a known example ID and a supported mode.

## Findings and checks

- The old filter removed cards, preventing direct comparisons. Verified all 18 combinations in Studio and reopened each JavaScript-generated SVG with the Python library. The import and interoperability tests cover the selector, saved settings and destination.
- The accessible name of the old Save SVG link omitted its visible label. Links now start with the visible action and include the design and mode. Keyboard focus follows moved or removed lines and moves to the preview on request. Invalid hex colors now have a visible hint and an accessible description.
- Checked Chromium layouts at 320, 375, 390, 560, 768, 851, 960 and 1280 CSS pixels. No horizontal page overflow was observed. Reviewed the narrow editor, sticky controls and an enlarged multiline example.
- Automated axe-core checks reported no violations after fixes on Studio, Help, Settings, Examples, Guide, Developers and About, including the expanded comparison explanation. These checks do not establish full accessibility conformance.
- Run npm run build, then python javascript/import_test.py and python javascript/interop_test.py with the Python library and Playwright Chromium installed. The gallery is generated during the build.

## Remaining hands-on checks

Try keyboard and screen reader navigation on real devices, particularly mobile Safari and Android Chrome. Check the downloadable codes at their intended physical size with multiple phone cameras. The close-up is a crop for comparison and is unsuitable for scan testing.
