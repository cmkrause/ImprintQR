# 4J.4a · What the generator can measure

This is a gap assessment based on the public ISO scopes and implementation guides below. Full paid procedures were not audited. No calibrated measurements were taken. Nothing in this study assigns an ISO grade or certifies a symbol.

| Reference | Relevant question | What we can establish locally | What is missing |
|---|---|---|---|
| [ISO/IEC 18004:2024](https://www.iso.org/standard/83389.html) | Does the underlying QR symbol follow encoding and layout rules? | Compare raw grids between encoders with identical streams. Check decoding against original text, geometry and reserved cells. | Normative reference decoding and broader conformance vectors. Successful decoding of modified artwork alone cannot prove compliance. |
| [ISO/IEC 15415:2024](https://www.iso.org/standard/76876.html) | How well was a physical 2D symbol printed? | Source-level diagnostics below. | A representative printed sample, prescribed calibrated acquisition and grading under stated illumination, aperture and application conditions. Use a suitable [ISO/IEC 15426-2 verifier](https://www.iso.org/standard/82440.html) for formal work. |
| [ISO/IEC 16480:2015](https://www.iso.org/standard/56829.html) | How should electronic symbols and general-purpose camera capture be assessed? | Report intended pixel pitch, preserve the border, simulate changes in sampling. | Measure the actual display, module size, illumination and camera setup. Treat projections on reflective screens as a separate field condition. |
| [ISO/IEC 24458:2022](https://www.iso.org/standard/78819.html) | How does reader or printer equipment perform? | Compare software configurations under a common test. | Equipment qualification and thermal-transfer printing are outside the generator release. |

## Map to engineering checks

| Attribute | Current evidence | Release decision |
|---|---|---|
| Decode | Exact expected text across multiple readers. The generator has its own required validators. | Gate on exact content. A detected polygon alone is insufficient. |
| Fixed patterns and quiet zone | [Source audit](geometry.csv) compares thresholded function modules against the original matched matrix, excludes all transmitted positions including remainder, and checks the complete white border. | Preserve the border. Keep the changed alignment count visible to developers. Do not paint over lettering to reduce it. |
| Unused error correction | Nominal changed words per block and weakest remaining reserve under three ink classifications. | Keep each block positive at each tested threshold. This deterministic count cannot substitute for measured UEC. |
| Contrast, modulation and reflectance margin | Three brightness cutoffs expose some sensitivity of colored ink. There is no calibrated reflectance measurement or local modulation grade. | Document ink and background. Verify actual paper, projector and screen conditions before a physical claim. |
| Axial and grid nonuniformity | The clean generated raster has square uniform modules. Simulated perspectives challenge the decoder. | Detect anisotropic resizing in placement tools if dimensions are known. Real placement and print distortion require capture. |
| Print growth | No physical ink or substrate in the software test. | Check deposited module dimensions with real specimens if print quality is claimed. |

The frozen panel has 24 designs. All source cells were uniform 16 × 16 pixel squares and all four-module borders white. Fifteen designs flipped 9, 14 or 17 alignment cells at the nominal threshold. No other fixed cells flipped. Every design retained at least one correctable word per block at all three cutoffs. The affected designs were exactly versions 7–10 in this panel. Version, content and artwork vary together. This cannot establish what caused a missed read.

The [GS1 colour and quality guide, section 4.2](https://ref.gs1.org/docs/2025/GS1-2D-colour-guide-i10-f-25-02-10) treats an overlay as damage. A percentage of correctable codewords is not an allowable fraction of image area. See also [Cognex parameter descriptions](https://docs.cognex.com/dmst_2541/web/EN/WebUI/Content/FlexID/Topics/External_Help/trucheck-parameters-iso-15415.htm) for practical terminology. These references do not prescribe a smartphone success target for ImprintQR.
