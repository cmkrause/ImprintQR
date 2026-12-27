# Phase 3E.5c · Exact destinations

This is a diagnostic study on synthetic [historical cases](../compatibility/README.md). No production settings, dependencies or historical scores changed. The 772 nonmatching outputs from the earlier panel all reproduced. They fall into two distinct groups. Counts include repeated images, related readers and overlapping profiles.

## Unicode

All 683 nonmatches from @nuintun/qrcode 5.1.0 became exact when its byte decoder was explicitly told to use UTF-8. This included plain QR codes. The original byte segment left the character encoding implicit.

We tested an explicit UTF-8 Extended Channel Interpretation (ECI 26) header in the QR data on the 12 non-ASCII URLs. It adds 12 bits. The harness first reproduces each original matrix without ECI to control for encoder differences. The following rows use the unmodified 12-reader panel, the original version, level, imprint and paired simulations.

| Imprinted designs | Clean exact / 432 | Simulated exact / 2,304 | Wrong outputs in either set |
|---|---:|---:|---:|
| Historical resilient | 393 | 1,740 | 228 |
| ECI with original masks | 432 | 1,882 | 0 |
| ECI with original masks except reserve repair | 432 | 1,896 | 0 |
| ECI with every mask reranked | 428 | 1,907 | 0 |

Case 28 lost its one-word reserve with mask 2. Changing to mask 6 restored the reserve. The repaired set also passed 168/168 ZXing C++ checks for both bytes and text at scales 3–16. The full rerank missed three legacy reads on case 52 and one WeChat read on 58. These are exploratory comparisons, with no universal guarantee. The repair strategy relies on historical mask choices and is not yet a production selection rule.

The gain is reader-specific. Removing @nuintun from the repair comparison leaves 1,704 simulated successes versus 1,740 originally. OpenCV emitted ECI support warnings. Plain ECI controls had 427/432 exact clean reads and seven simulated wrong outputs from the legacy reader. Test broader scripts, mixed text, emoji, combining characters and version boundaries in both libraries before adopting ECI. Keep ASCII unchanged. Do not silently rewrite or normalize destinations.

## Legacy reader

In case 5, qrcode-reader 1.0.4 changed two characters starting at zero-based index 124, introducing a control character. The same mask without lettering read correctly at all three clean scales. Of 89 legacy mismatches, 68 occurred on simulated plain codes. Six clean mismatches were case 5 across two profiles and three scales.

The installed reader's single-error branch builds a JavaScript array using one numeric constructor argument. This specifies a length instead of storing the error location. A temporary local copy using a single-element array literal instead returned exact text for **89/89** historical mismatches. Across the separate 96 clean mask checks for cases 5 and 47 and their controls, all six wrong outputs became exact, 30 correct outputs stayed exact and 60 misses remained misses. The temporary copy was discarded. Report unmodified reader results separately and avoid using this reader alone to verify exports. No upstream change was submitted.

## Placement regression

Case 47 kept the original placement. Original mask 5 returned 34/36 exact clean reads. Mask 6 passed the three screening readers but fell to 32/36 because WeChat missed one scale and the legacy reader missed three. Mask 3 passed all 36 with three spare words in the weakest block. This is evidence for testing alternative centered masks and monitoring regressions outside the selection panel. A per-case exception would give no independent evidence.

## Reproduce

Follow the [compatibility setup](../compatibility/README.md) through copying readers.mjs. From the repository root run the commands below. The scripts only need synthetic fixtures. The trace stores short escaped mismatch samples and should not be used with private URLs.

```sh
export PYTHONPATH=python/src
cp experiments/destinations/trace.mjs build/compat/
for script in audit probe control verify; do
  python experiments/destinations/"$script".py || exit 1
done
```

The standalone report.py summarizes saved results. In trace.csv and control.csv, indices 0–2 are clean scales 4, 8 and 16 followed by the prior 16 simulations. In probe.csv, ECI rows use that same order. Non-ECI mask probes use just the three clean scales. Scores use 1 for exact, 0 for no result and X for nonmatching. The ranked rows record the highest reserve, then fewest damaged words, then lowest mask when different from the historical mask. The local reader control requires the exact tested package and aborts if the source expression differs.
