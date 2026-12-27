# Prepublication audit · Editable design format 1

Selection remains at 0.6. The initial editable file format uses version 1. Both importers require the [documented top-level fields](../specification/design.md) and verify the destination before regenerating. Unsupported versions fail even with settings-only recovery enabled. Unpublished exports with other schemas, including extra fields, are outside this contract. The internal Tiny5 bitmap revision is independent.

## Findings and changes

| Area | Finding | Action |
|---|---|---|
| Editable files | Two development revisions and a migration test had no published consumers. | Use one schema and test rejection of unsupported versions, missing fields and extra fields. |
| Diagnostics | The verified candidate count was always one and the simulation score was always null. | Remove both fields from runtime results and declarations. Keep the weakest block margin, damaged codeword count and actual generation attempts. |
| Scoring | Historical blur, rotation and penalty functions shipped in the wheel. The old TypeScript scorer remained in the library source but was absent from the bundle. | Keep these tools in [the resilience experiments](resilience/) and update their callers. |
| Artwork | Python translated the current background names to older internal names. | Use block, lines and outline directly. The packed Tiny5 reader retains BDF metrics without requiring a BDF file at runtime. |
| Package contents | The libraries require no historical experiment code. | Add wheel and tarball checks for experimental paths, retired scoring code and obsolete diagnostics. |

The ordinary QR compatibility helpers remain intentional public APIs. The current block-damage calculation, scale validation, original-artwork checks and explicit recovery option serve separate purposes. None depends on the retired simulator. Reproduce historical measurements at the commit that produced them when they require a superseded API.

## Local verification

The Python unit suite, JavaScript build and tests, installed wheel and npm tests, TypeScript consumer, browser compatibility, offline bundle, editable import checks and distribution notices passed. All 36 [regression fixtures](batch/) retained their ranked selections and cross-language grid agreement. Physical validation remains pending.
