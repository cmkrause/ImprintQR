# Phase 3E.5 validation plan

Freeze the following before generating the 72 reserved designs. The benchmark uses development cases only. No tuning or fixture exclusion on the reserved set.

## Candidate and controls

- Primary candidate: algorithm 0.5 resilient, UTF-8 byte mode, unchanged design settings, default size and correction bounds, four-module quiet zone and 16 pixels per module at export. One modeled spare codeword per block. Rank by highest minimum remaining margin, fewest changed words, then mask number. Preserve native validation, export checks, artwork and the three-version recovery bound in the [specification](../../specification/algorithm.md).
- Primary comparator: legacy 0.4 fast at commit 5a571f855edd014c5863effd8d14a04d57e4ceae, the same baseline used for the development target. Secondary comparator: strict 0.5 fast, isolating the effect of ranking. Use the original design settings throughout. Do not silently substitute a plain code.
- Evaluate each generator separately. Save versions, masks, margins, correction levels, selected dimensions and generation failures. Check exact destination strings, including Unicode. Report any disagreement between implementations. Do not drop failed cases.

## Acceptance and reporting

1. Require generation for all 72 default designs, intact imprint pixels, both formats and exact clean reads by both readers at every integer scale 3 through 16. Reopen PNG and independently rasterize SVG at the requested size. Record 1 and 2 separately as tiny-size diagnostics. Verify each returned size, and count refusals separately. No wrong payloads accepted. Any unexplained clean failure blocks a release recommendation.
2. Use the same 16 [stress conditions](../resilience/README.md) on each generated matrix, with three fresh paired seeds. Call samples with the reserved ID plus 40000, 50000 and 60000. These are 3,456 exposures per generator and profile. Measure Python outputs with jsQR and JavaScript outputs with ZXing-C++. Count unreadable or wrong results as failures and break out nonmatches. A generation failure counts as all 48 failures. Report both size regimes and per-design gains and losses.
3. Target at least 10% relative reduction in failures versus legacy fast separately in both directions. If baseline failures are zero the relative target is undefined. Report numerator and denominator, percentage-point differences, and paired uncertainty by resampling complete imprint-label clusters, retaining all their designs and exposures (10,000 draws, seed 432). If the gain is uncertain or misses target, do not claim a general advantage. Report the strict-fast comparison separately even if unfavorable.
4. Keep additional decoder and physical tests separate. The reserved sample is small and shares template families with development. If results motivate a change, keep this run in the record and prepare new independent cases before retesting a revised candidate.
