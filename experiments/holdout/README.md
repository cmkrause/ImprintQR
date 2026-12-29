# Phase 4J.6 · Independent campus comparison

The [plan and 600 requests](PLAN.md) were [committed before generation](https://github.com/cmkrause/ImprintQR/commit/cff9b5761813898289b2485029da45f0546ff929). Each request uses an original NCES IPEDS directory link from a distinct .edu domain. URL lengths range from 15 to 100 bytes, with median 39.5. No previous 4J development domain was reused. This evaluates plausible campus outreach links under assigned constraints. It does not sample QR scans in the wild.

## Generation under the assigned limits

| Slot at 4 px/module | Version ceiling | 0.7 successes | 0.8 successes | New | Still rejected |
| --- | ---: | ---: | ---: | ---: | ---: |
| 168 px | 4 | 62 | 67 | 5 | 83 |
| 180 px | 5 | 130 | 132 | 2 | 18 |
| 216 px | 7 | 150 | 150 | 0 | 0 |
| 256 px | 9 | 150 | 150 | 0 | 0 |
| All | | 492 | 499 | 7 | 101 |

Both generators preserved every previous success and agreed on every decision and successful RGB grid. Acceptance rose from 82.00% to 83.17%, a 1.17 percentage point increase. The fallback resolved 7/108 previous rejections (6.48%). Of those seven, three used INFO, three JOIN and one APPLY. Each destination was on a different new domain. All seven reopened exactly from editable PNG and SVG in both libraries. No lower correction floor, altered lettering or URL change was needed.

| Field and label | Requests | Retained | Recovered | Rejected |
| --- | ---: | ---: | ---: | ---: |
| Campus · INFO | 120 | 102 | 3 | 15 |
| Admissions · JOIN | 120 | 105 | 3 | 12 |
| Financial aid · AID | 120 | 117 | 0 | 3 |
| Application · APPLY | 120 | 80 | 1 | 39 |
| Net price · COST | 120 | 88 | 0 | 32 |

Field and label vary together. The counts cannot isolate the effect of label length or destination type.

## SDK results and decision

**The incremental utility criterion passed.** Both SDKs returned exactly the expected destination for every generated design in each orientation. Recovered IDs 16, 48, 100, 161, 164, 236 and 393 all passed. No previous success changed. There were zero unexpected results, errors or misses on any arm.

| Reader | Orientation | Lettered I | Source M | Ordinary N | Recovered within I |
| --- | --- | ---: | ---: | ---: | ---: |
| Apple Vision revision 4, macOS 15.8.3 | Upright | 499/499 | 499/499 | 600/600 | 7/7 |
| Apple Vision | 180° | 499/499 | 499/499 | 600/600 | 7/7 |
| Google ML Kit 17.3.0, Android API 35 emulator | Upright | 499/499 | 499/499 | 600/600 | 7/7 |
| Google ML Kit | 180° | 499/499 | 499/499 | 600/600 | 7/7 |

For each platform, 499/600 requests produced an exact readable lettered output within the cap. All 101 losses at the request level were generation rejections. Ordinary N was generated without the ceiling and 19 of those ordinary grids exceeded their assigned slot. The matched plain M comparison is possible only for available grids. Neither plain control recorded a paired win or loss on those 499.

For each SDK separately, using one upright observation per available destination, the one-sided 95% lower bound for exact reading is 99.40%. The conservative paired lower bound for I minus M is −0.60 percentage points. These pass the prespecified 99% and −1 point thresholds for clean, four-pixel-per-module generated images under the independent-destination model. The recovered subset alone has a lower bound of 65.18% (7/7), insufficient to establish 99% reliability for that subgroup. Rotations and repeated readers do not increase the number of independent destinations. The software checks do not measure real phone cameras, lighting, distance or motion.

## What to change next

Keep the failure-only fallback and the existing successful-grid ranking. A useful next feature would be to show the width of a verified alternative when a user's chosen size cannot fit. Offer the choice once. Keep the original cap until the user changes it.

In an **exploratory** [follow-up](space.csv) only on the 101 remaining rejections, removing the ceiling without changing any other input yielded these widths for the first standard result at four pixels per module, including the border.

| Original slot | 180 px | 196 px | 212 px |
| --- | ---: | ---: | ---: |
| 168 px | 60 | 23 | 0 |
| 180 px | 0 | 17 | 1 |

A 196 px slot could accommodate 100 of the 101 standard outputs. These are sufficient widths in this sample, not proven minima. They are outside the mobile comparison and should not be interpreted as viewing-distance or print recommendations. Avoid universal sizing rules based on this sample. The 150 URLs assigned to each width differ.

Next, use the [4J.7 physical pilot](../external/ACCEPTANCE.md) to test matched prints, screens and projections at realistic distances. Track the seven recoveries as a targeted subgroup. Keep them separate from the unselected field panel.

[Reproduction instructions](REPLAY.md) · [Reference run](https://github.com/cmkrause/ImprintQR/actions/runs/52542941216) · [Python](generation.csv) · [JavaScript](javascript.csv) · [Vision](vision.csv) · [ML Kit](mlkit.csv) · [Paired results](summary.csv)
