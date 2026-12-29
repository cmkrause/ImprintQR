# Phase 4J.4 · External validation of selection 0.7

**Proceed to a failure-only 0.8 prototype. Keep the grid of every successful 0.7 request.** The clearest practical intervention is to give the code more room. No new default mask rule is warranted. The results do not establish physical scan rates or a formal ISO grade.

[Standards assessment](STANDARDS.md) · [OpenQR replay](agreement.csv) · [Paired reads](paired.csv) · [Photo results](aligned.csv) · [Release criteria](ACCEPTANCE.md) · [Reproduce](REPLAY.md)

## Can we reproduce the outside benchmark?

We ran all 907 cells × 16 seeded captures × four readers of the main [OpenQR study](https://github.com/open-qr/scannability-benchmark/tree/8653cff4ff233ad64954f088160b76ae09132349). Comparing each success flag to the original data gave **58,047 agreements out of 58,048**. The only difference was OpenCV on sample 10 of cell 719a78e678b7, an unobscured medium URL at Q and four pixels per module. We obtained 16/16 versus 15/16 published. Three fresh decoder instances each returned 16/16 on local replay. The cause remains unresolved. This checks reproducibility of the software test. It does not validate the capture simulation against phones.

## What did the lettering cost?

We replaced the renderer while keeping OpenQR's capture function, random draw order and four decoders. Twelve URLs include the three upstream payloads and nine previously used, deliberately long campaign URLs. Each appears with JOIN and GEOG / 001. This is a targeted engineering panel of 24 designs. Counts across 16 seeds per design reflect repeated captures, not 384 independent URLs. The generator and artwork remain unchanged.

- **I** is ImprintQR 0.7. **M** restores the original modules with the same version, EC, mask and encoding. This is the best control for the cost of the imprint.
- **N** is python-qrcode with ordinary defaults. Its grid may be smaller or larger. At equal module pitch the full symbols can occupy different widths. At 192 px all share a width.
- The following counts require exact content on all four OpenQR readers on the same capture. One miss is enough to lose agreement. The supplemental jsQR results are separate.

| Capture | I | M | N |
|---|---:|---:|---:|
| Clean, 4 px/module | 23/24 | 23/24 | 22/24 |
| 3 px/module | 87/384 | 302/384 | 279/384 |
| 4 px/module | 322/384 | 359/384 | 351/384 |
| 6 px/module | 352/384 | 362/384 | 356/384 |
| 8 px/module | 368/384 | 359/384 | 362/384 |
| Fixed width 192 px | 225/384 | 355/384 | 343/384 |

The same clean design (ID 8) missed in OpenCV in all three arms. At three pixels the imprint had a substantial cost versus M. At six the net gap was 10/384. The reversal at eight does not establish that lettering helps. Capture draws vary between pitch settings. In the three upstream payloads alone, agreement reached 96/96 in all arms at eight pixels. Do not turn these selected cases into a universal minimum.

For Studio, continue showing four pixels per module as an initial sizing target. When space permits, suggest testing six for dense designs or difficult viewing. At version 8 with the standard border these translate to 228 and 342 pixels across. A larger file placed at the same tiny size may have no effect. Test in the final presentation from the farthest seat.

### Reader sensitivity

| Reader on I | Clean /24 | 3 px /384 | 4 px /384 | 6 px /384 | 8 px /384 | 192 px /384 |
|---|---:|---:|---:|---:|---:|---:|
| ZBar | 24 | 316 | 378 | 380 | 381 | 334 |
| OpenCV | 23 | 89 | 329 | 355 | 371 | 234 |
| WeChat | 24 | 384 | 384 | 384 | 384 | 384 |
| ZXing-C++ | 24 | 384 | 383 | 384 | 384 | 384 |
| jsQR, supplemental | 24 | 347 | 381 | 384 | 384 | 364 |

At four pixels, OpenCV lost 35 matched successes and recovered five. ZXing lost one, ZBar lost six and jsQR matched the same 381 successes as M. The unanimous result overweights OpenCV for any audience that rarely uses it. Conversely, keeping only the generator validators would hide real failures in other readers. WeChat and ZXing have related decoding lineage. Software readers do not represent independent votes or the phone market.

No nonempty wrong strings were reported in 29,160 reader calls across these three arms. The native phone apps and mobile SDKs were not tested here. OpenQR's success-only replay flags cannot establish wrong-string counts for the original study.

### Alignment and the decision to stop tuning

Among the 15 designs that altered an alignment pattern, agreement at four pixels was 193/240 versus 220/240 matched. The nine that did not alter one scored 129/144 versus 139/144. At six pixels the corresponding results were 209/240 versus 219/240 and 143/144 versus 143/144. These are exactly the higher and lower version groups. The comparison cannot isolate the role of alignment. Retain the [individual cases](cases.csv) for phone testing and do not automatically alter lettering.

## Photographs measure a different outcome

We ran four pyqrbench readers on 536 BoofCV photographs in 16 categories. The 1,232 reference polygons mark positions. Count a matched polygon with nonempty decoded text, not exact destination accuracy. Different APIs can return different numbers of codes. The seven dense pages alone contain 420 symbols. Report those separately before drawing conclusions about typical single-code work.

The standard loader applies EXIF rotation to 24 photos. On the first dense page a reference x coordinate exceeds 3,600 pixels but the auto-rotated width is only 3,024 pixels. We kept [the original run](categories.csv) and [retested those photos](stored.csv) using the stored raster orientation throughout. The stored-orientation recheck of lots/image001 did not complete within six minutes. The corrected comparison omits that one dense page for all readers. All 529 photos outside the dense group were scored in both summaries. This changes both the coordinate alignment and the orientation seen by the algorithm. It is not a pure measurement of decoder rotation tolerance.

| Stored orientation | Symbols | ZBar | OpenCV | WeChat | ZXing-C++ |
|---|---:|---:|---:|---:|---:|
| Excluding the seven dense pages | 812 | 324 | 283 | 516 | 553 |
| Nominal | 78 | 52 | 38 | 66 | 72 |
| Monitor | 17 | 0 | 17 | 16 | 17 |
| Glare | 53 | 17 | 7 | 36 | 23 |
| Blur | 65 | 23 | 15 | 37 | 33 |
| High version | 37 | 10 | 2 | 7 | 33 |

OpenCV did well on monitors and poorly on high versions. WeChat led on glare and blur despite its perfect results on the synthetic imprinted captures. Keep a breakdown by environment. Do not use any one of these readers as a proxy for all phones.

On the six completed dense pages, ZXing returned text for 351/360 matched symbols, OpenCV 280/360, ZBar 44/360 and WeChat 0/360. These pages test multi-symbol behavior. They are a poor model of a lecture slide with one QR code.

## What moves forward

The [frozen regression file](baseline.csv) reproduced 376 prior successful layouts, and the existing generator rejected all 28 deliberately smaller ceilings. Phase 4J.5 should leave the former untouched and attempt to rescue the latter only after normal generation fails. Keep the current correction floors and test all sizes. Phase 4J.6 should use new domains and mobile SDKs. Save field claims for the 4J.7 physical pilot. The [acceptance plan](ACCEPTANCE.md) defines what warrants reopening selection research.
