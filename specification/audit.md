# Initial comparison

> Historical results reflect the settings tested at the time. See [current API defaults](../README.md#shared-options) for new projects.

Compared the August 17 Python generator with Studio revision cfcf8c4. The attendance application, forms, batch jobs, templates and desktop dependencies are excluded from this project.

| Decision | Original Python | Original Studio | Behavior at the initial refactor |
|---|---|---|---|
| Font | Bundled Tiny5 with download fallback | Relative fetch | Identical BDF, packaged locally and embedded at JS build time |
| Search start | Version 1 | First geometric fit | First geometric fit |
| Correction order | H Q M L | L M Q H | H Q M L within each version |
| Mask selection | Weighted degradation tests | First clean decode | Two documented profiles retained |
| Decoder | ZXing-C++ | jsQR | Preserved |
| Output | Pillow image | Canvas | Python image or JS module pixels with optional canvas rendering |

The Studio already used TypeScript. The refactor separates its React UI from the package and removes DOM requirements for generating module pixels. Python no longer needs the desktop application or a network font cache. The preview API renames make_vanity_qr and generateVanityQR to generate. Existing attendance scripts should continue using their original module until migrated.

## Observations from the shared cases

Each cell lists version / correction / mask. These observations are diagnostic, not fixed expected outputs across dependency versions.

| Mode | Python | JavaScript |
|---|---|---|
| box | 3 / H / 0 | 4 / H / 0 |
| boxes | 6 / H / 6 | 6 / H / 0 |
| outline | 6 / H / 6 | 5 / H / 5 |

All three refactored Python images matched their original RGB pixels. Both engines recovered their respective payloads in local round-trip tests. Differences in accepted versions occur before mask ranking. Isolate encoder segmentation, bitmap rendering and decoder acceptance with common matrix fixtures before attributing the cause.

## Before a stable release

Add independent cross-decoder tests for both engines, payload boundaries, Unicode, extreme aspect ratios and physical scans. Benchmark the cost of a shared resilience profile before changing Studio latency. Review dependencies, distribution notices and project licensing before publishing packages.

See the [encoder comparison and browser benchmark](../experiments/README.md) for the follow-up investigation.
