# Replay 4J.6

Use the [frozen plan](PLAN.md) and [request list](sample.csv) committed at [cff9b57](https://github.com/cmkrause/ImprintQR/commit/cff9b5761813898289b2485029da45f0546ff929). The payloads are public directory strings. Do not follow links. The snapshot is sufficient to rerun the test. To reconstruct the list, run sample.py with the original HD2024.zip and the private [188 development inputs](../variants/REPLAY.md) as arguments. Compare stdout with sample.csv.

For offline analysis run `python experiments/holdout/report.py` with SciPy installed and assertions enabled. This checks the populations, compares Python and JS hashes, validates file coverage, lists successful shared recoveries and regenerates summary.csv. Gain and loss are I-only and control-only exact returns on matched pairs. For the conservative paired bound, subtract the one-sided 95% exact upper bound on control-only reads from zero. Bounds apply separately to each comparison.

## Fresh run

Use separate working directories for outputs. From the repository root at [0959dea](https://github.com/cmkrause/ImprintQR/commit/0959deaad0279a1d03ead9b54c0d385d98a69e55) with these analysis scripts added, set OLD to an absolute checkout of 45f2a4e69fd21bea17edec33f9333c64ae3d4668. Use Python 3.12 with qrcode 8.3.1, segno 1.6.6, Pillow 13.0.0 and zxing-cpp 3.2.2. Use Node 24 and run npm ci and npm run build in both checkouts.

```sh
D="$PWD/experiments/holdout"
T=$(mktemp -d)
cp -R "$OLD/python/src/imprintqr" "$T/imprint07"
export PYTHONPATH="$PWD/python/src:$T"
(cd "$T" && python "$D/generate.py" inputs)
cmp "$T/generation.csv" "$D/generation.csv"
(echo id,status,rgb4 && node "$D/check.mjs" "$OLD") > "$T/javascript.csv"
cmp "$T/javascript.csv" "$D/javascript.csv"
python "$D/space.py" > "$T/space.csv"
cmp "$T/space.csv" "$D/space.csv"
```

The [workflow](../../.github/workflows/holdout.yml) runs the paired SDK readers against the same files, checks names and order against cases.tsv and saves each reader CSV. The generation manifest SHA-256 in [the reference run](https://github.com/cmkrause/ImprintQR/actions/runs/52542941216) matched the local file. The per-file statuses can also be reconstructed from the READS line in each job log using the local cases.tsv order. 1 indicates one exact text, 0 no detection, X an unexpected result (including multiple or nonmatching returns), E a reader error. Log ordering is N then I and M where available, upright then half turn for each. The RGB hashes cover native 4 px/module images with four white border modules. The supplemental uncapped spacing check in space.py only measures generator output. It is excluded from the SDK population.
