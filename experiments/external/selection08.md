# Phase 4J.5 · Selection 0.8

Keep the existing search first. Only try alternative encodings after a lettered ASCII request with a maximum version below 40 fails in byte mode. Keep the visible design, destination, existing three-version recovery bound and correction floors. See the [selection rules](../../specification/algorithm.md). Studio shows screen sizing guidance and optional diagnostics. The libraries accept version ceilings and Studio honors saved limits on import. New Studio designs still default to version 40 as the upper limit.

## Frozen development checks

| Check | Result |
| --- | --- |
| Previously successful designs from 188 destinations | 376/376 original RGB hashes preserved in both libraries |
| Selected ceilings previously rejected | 28/28 recovered by both libraries |
| Cross-language comparison | 404/404 matching grids, versions, levels, masks, minimum reserves and alignment counts |
| Editable recovery outputs | 112/112 same-library round trips preserved destination and grid across both formats and libraries |

Each lettered candidate returned by either library passed its exact destination check at 3, 4, 5, 6, 8, 10, 12 and 16 pixels per module and at export size. The validators are ZXing-C++ in Python and jsQR in JavaScript. Every returned design retained at least one correctable word per block at cutoffs 96, 128 and 160.

The 28 cases were selected after earlier exploration showed an alternative could work. These are regression checks. They cannot estimate the fraction of arbitrary failed requests that will recover or predict phone scan rates.

## Timing sample

Warm interleaved generations on the same host, alternating which release went first. The two language benchmarks ran concurrently. Three warmups per implementation, every eighth ordinary design in baseline order starting with the first (47 cases, one artwork subset), then all 28 ceilings. Each measurement includes the complete generation call, excluding export. p95 uses nearest rank. The comparison is against [the preceding commit](https://github.com/cmkrause/ImprintQR/commit/45f2a4e69fd21bea17edec33f9333c64ae3d4668).

| Library and outcome | Median ms | p95 ms | Max ms |
| --- | ---: | ---: | ---: |
| Python 0.7 success | 85.2 | 232.0 | 321.4 |
| Python 0.8 success | 85.1 | 221.4 | 298.1 |
| JavaScript 0.7 success | 161.0 | 304.6 | 350.6 |
| JavaScript 0.8 success | 178.4 | 307.5 | 318.2 |
| Python 0.7 rejection | 116.3 | 287.5 | 289.3 |
| Python 0.8 recovery | 141.6 | 332.9 | 463.8 |
| JavaScript 0.7 rejection | 103.4 | 222.0 | 244.1 |
| JavaScript 0.8 recovery | 191.9 | 302.9 | 334.7 |

Both ordinary medians cleared the 2× limit in this sample. These are single-run measurements with machine and scheduling noise. The maxima are observed values. An exhausted fallback can cost more.

## Replay and next decision

After building with npm ci and npm run build, use the [private input reconstruction](../variants/REPLAY.md) and the Python dependencies in [REPLAY.md](REPLAY.md). From the repository root run the following with assertions enabled.

```sh
PYTHONPATH=python/src python experiments/external/regression.py /path/to/inputs.csv --recover
PYTHONPATH=python/src python experiments/external/check08.py /path/to/inputs.csv
```

Keep third-party destinations local. Public tests include synthetic numeric, alphanumeric, mixed and byte-split examples. Leave ranking frozen. In 4J.6 preselect new domains and realistic ceilings, count every rejection and compare both mobile SDKs with matched controls using the [acceptance plan](ACCEPTANCE.md). Reserve physical claims for the 4J.7 pilot.
